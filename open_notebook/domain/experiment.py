from __future__ import annotations

from typing import Any, ClassVar, Dict, List, Optional

from loguru import logger
from pydantic import BaseModel, Field, field_validator
from surrealdb import RecordID

from open_notebook.database.repository import ensure_record_id, repo_query
from open_notebook.domain.base import ObjectModel
from open_notebook.exceptions import DatabaseOperationError, InvalidInputError

VALID_RUN_TYPES = {"reproduction", "baseline", "ablation", "proposed", "hpo"}
VALID_RUN_STATUSES = {
    "planned",
    "running",
    "matched",
    "completed",
    "failed",
    "discarded",
}


class MetricDefinition(BaseModel):
    name: str
    higher_is_better: bool = True
    unit: Optional[str] = None
    decimals: int = 2


def _to_float(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def compute_metric_deltas(
    metrics: Dict[str, Any], reported_metrics: Dict[str, Any]
) -> Dict[str, float]:
    """Compute actual - reported delta for every shared numeric metric key."""
    deltas: Dict[str, float] = {}
    if not metrics or not reported_metrics:
        return deltas
    for key, actual_raw in metrics.items():
        if key not in reported_metrics:
            continue
        actual = _to_float(actual_raw)
        reported = _to_float(reported_metrics[key])
        if actual is not None and reported is not None:
            deltas[key] = round(actual - reported, 6)
    return deltas


class ExperimentGroup(ObjectModel):
    table_name: ClassVar[str] = "experiment_group"
    nullable_fields: ClassVar[set[str]] = {"description"}

    notebook: str
    name: str
    description: Optional[str] = None
    primary_metrics: List[Dict[str, Any]] = Field(default_factory=list)
    ablation_factors: List[str] = Field(default_factory=list)

    @field_validator("id", "notebook", mode="before")
    @classmethod
    def coerce_record_id(cls, value: Any) -> Any:
        if isinstance(value, RecordID):
            return str(value)
        return value

    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise InvalidInputError("Experiment group name cannot be empty")
        return v.strip()

    def _prepare_save_data(self) -> Dict[str, Any]:
        data = super()._prepare_save_data()
        if data.get("notebook"):
            data["notebook"] = ensure_record_id(str(data["notebook"]))
        return data

    @classmethod
    async def get_by_notebook(cls, notebook_id: str) -> List["ExperimentGroup"]:
        try:
            rows = await repo_query(
                "SELECT * FROM experiment_group WHERE notebook = $notebook ORDER BY created DESC",
                {"notebook": ensure_record_id(notebook_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching experiment groups for {notebook_id}: {e}")
            raise DatabaseOperationError(
                f"Failed to fetch experiment groups: {e}"
            ) from e

    async def get_runs(self) -> List["ExperimentRun"]:
        if not self.id:
            return []
        return await ExperimentRun.get_by_group(self.id)


class ExperimentRun(ObjectModel):
    table_name: ClassVar[str] = "experiment_run"
    nullable_fields: ClassVar[set[str]] = {
        "model_name",
        "dataset",
        "seed",
        "hardware",
        "repo_url",
        "git_commit",
        "run_command",
        "hypothesis",
        "notes",
        "parent_run",
    }

    group: str
    notebook: str
    name: str
    run_type: str = "proposed"
    status: str = "planned"
    is_paper_reported: bool = False
    model_name: Optional[str] = None
    dataset: Optional[str] = None
    hyperparams: Dict[str, Any] = Field(default_factory=dict)
    ablation_flags: Dict[str, bool] = Field(default_factory=dict)
    seed: Optional[int] = None
    hardware: Optional[str] = None
    compute_cost: Dict[str, Any] = Field(default_factory=dict)
    repo_url: Optional[str] = None
    git_commit: Optional[str] = None
    run_command: Optional[str] = None
    metrics: Dict[str, Any] = Field(default_factory=dict)
    reported_metrics: Dict[str, Any] = Field(default_factory=dict)
    hypothesis: Optional[str] = None
    notes: Optional[str] = None
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    source_refs: List[str] = Field(default_factory=list)
    parent_run: Optional[str] = None

    @field_validator("id", "group", "notebook", "parent_run", mode="before")
    @classmethod
    def coerce_record_id(cls, value: Any) -> Any:
        if isinstance(value, RecordID):
            return str(value)
        return value

    @field_validator("source_refs", mode="before")
    @classmethod
    def coerce_source_refs(cls, value: Any) -> List[str]:
        if not value:
            return []
        return [str(item) for item in value if item]

    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise InvalidInputError("Experiment run name cannot be empty")
        return v.strip()

    @field_validator("run_type")
    @classmethod
    def validate_run_type(cls, v: str) -> str:
        if v not in VALID_RUN_TYPES:
            raise InvalidInputError(
                f"Invalid run_type '{v}'. Must be one of: {', '.join(sorted(VALID_RUN_TYPES))}"
            )
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_RUN_STATUSES:
            raise InvalidInputError(
                f"Invalid status '{v}'. Must be one of: {', '.join(sorted(VALID_RUN_STATUSES))}"
            )
        return v

    def _prepare_save_data(self) -> Dict[str, Any]:
        data = super()._prepare_save_data()
        if data.get("group"):
            data["group"] = ensure_record_id(str(data["group"]))
        if data.get("notebook"):
            data["notebook"] = ensure_record_id(str(data["notebook"]))
        if data.get("parent_run"):
            data["parent_run"] = ensure_record_id(str(data["parent_run"]))
        if data.get("source_refs"):
            data["source_refs"] = [
                ensure_record_id(str(ref)) for ref in data["source_refs"] if ref
            ]
        return data

    def metric_deltas(self) -> Dict[str, float]:
        return compute_metric_deltas(self.metrics, self.reported_metrics)

    async def sync_relations(self) -> None:
        """Synchronize reproduces and derived_from SurrealDB relation edges."""
        if not self.id:
            return
        run_rid = ensure_record_id(self.id)
        try:
            await repo_query(
                "DELETE reproduces WHERE in = $run_id", {"run_id": run_rid}
            )
            await repo_query(
                "DELETE derived_from WHERE in = $run_id", {"run_id": run_rid}
            )
            for src_id in self.source_refs or []:
                if src_id:
                    await self.relate("reproduces", src_id)
            if self.parent_run:
                await self.relate("derived_from", self.parent_run)
        except Exception as e:
            logger.warning(
                f"Failed syncing relations for experiment_run {self.id}: {e}"
            )

    def get_context(self, context_size: str = "long") -> Dict[str, Any]:
        """Return compact structured dict for Notebook Chat context injection."""
        context: Dict[str, Any] = {
            "id": str(self.id or ""),
            "name": self.name,
            "run_type": self.run_type,
            "status": self.status,
            "is_paper_reported": self.is_paper_reported,
            "model_name": self.model_name,
            "dataset": self.dataset,
            "metrics": self.metrics,
            "reported_metrics": self.reported_metrics,
            "metric_deltas": self.metric_deltas(),
        }
        if context_size == "long":
            context.update(
                {
                    "hyperparams": self.hyperparams,
                    "ablation_flags": self.ablation_flags,
                    "compute_cost": self.compute_cost,
                    "seed": self.seed,
                    "hardware": self.hardware,
                    "git_commit": self.git_commit,
                    "hypothesis": self.hypothesis,
                    "notes": self.notes,
                }
            )
        return context

    @classmethod
    async def get_by_group(cls, group_id: str) -> List["ExperimentRun"]:
        try:
            rows = await repo_query(
                "SELECT * FROM experiment_run WHERE group = $group ORDER BY created ASC",
                {"group": ensure_record_id(group_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching experiment runs for group {group_id}: {e}")
            raise DatabaseOperationError(f"Failed to fetch experiment runs: {e}") from e

    @classmethod
    async def get_by_notebook(cls, notebook_id: str) -> List["ExperimentRun"]:
        try:
            rows = await repo_query(
                "SELECT * FROM experiment_run WHERE notebook = $notebook ORDER BY created DESC",
                {"notebook": ensure_record_id(notebook_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(
                f"Error fetching experiment runs for notebook {notebook_id}: {e}"
            )
            raise DatabaseOperationError(f"Failed to fetch experiment runs: {e}") from e

    @classmethod
    async def list_filtered(
        cls,
        notebook_id: Optional[str] = None,
        group_id: Optional[str] = None,
        status: Optional[str] = None,
        run_type: Optional[str] = None,
    ) -> List["ExperimentRun"]:
        clauses: List[str] = []
        params: Dict[str, Any] = {}
        if notebook_id:
            clauses.append("notebook = $notebook")
            params["notebook"] = ensure_record_id(notebook_id)
        if group_id:
            clauses.append("group = $group")
            params["group"] = ensure_record_id(group_id)
        if status:
            clauses.append("status = $status")
            params["status"] = status
        if run_type:
            clauses.append("run_type = $run_type")
            params["run_type"] = run_type
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        try:
            rows = await repo_query(
                f"SELECT * FROM experiment_run{where} ORDER BY updated DESC", params
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(f"Error querying experiment runs: {e}")
            raise DatabaseOperationError(f"Failed to query experiment runs: {e}") from e
