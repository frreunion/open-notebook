from __future__ import annotations

from typing import Any, ClassVar, Dict, List, Optional

from loguru import logger
from pydantic import BaseModel, Field, field_validator
from surrealdb import RecordID

from open_notebook.database.repository import ensure_record_id, repo_query
from open_notebook.domain.base import ObjectModel
from open_notebook.exceptions import DatabaseOperationError, InvalidInputError


class MatrixColumn(BaseModel):
    key: str
    label: str
    prompt_instruction: str
    data_type: str = "text"


DEFAULT_DL_MATRIX_COLUMNS: List[Dict[str, str]] = [
    {
        "key": "problem",
        "label": "Problem",
        "prompt_instruction": "Core research problem or limitation of prior work that this paper addresses.",
        "data_type": "text",
    },
    {
        "key": "method",
        "label": "Method & Backbone",
        "prompt_instruction": "Proposed architecture, algorithm, loss, or backbone model (e.g. Transformer, Diffusion, LoRA).",
        "data_type": "text",
    },
    {
        "key": "training_paradigm",
        "label": "Training / Adaptation",
        "prompt_instruction": "Training setup, supervision, fine-tuning/RLHF/SFT/zero-shot paradigm, or inference scheme.",
        "data_type": "text",
    },
    {
        "key": "benchmarks",
        "label": "Benchmarks",
        "prompt_instruction": "Datasets and evaluation benchmarks used (include splits if stated).",
        "data_type": "tags",
    },
    {
        "key": "key_results",
        "label": "Key Results",
        "prompt_instruction": "Main quantitative metrics and improvements over baselines with exact numbers.",
        "data_type": "metrics",
    },
    {
        "key": "compute_efficiency",
        "label": "Compute & Efficiency",
        "prompt_instruction": "Parameter count, FLOPs, GPU hours, VRAM, throughput, or inference latency if reported.",
        "data_type": "text",
    },
    {
        "key": "code_weights",
        "label": "Code / Weights",
        "prompt_instruction": "GitHub, HuggingFace, or project page URLs if explicitly present; otherwise 'Not stated'.",
        "data_type": "link",
    },
    {
        "key": "limitations",
        "label": "Limitations & Gaps",
        "prompt_instruction": "Author-stated limitations, failure modes, or open research gaps.",
        "data_type": "text",
    },
]


class LiteratureMatrix(ObjectModel):
    table_name: ClassVar[str] = "literature_matrix"
    nullable_fields: ClassVar[set[str]] = {"description"}

    notebook: str
    name: str
    description: Optional[str] = None
    columns: List[Dict[str, Any]] = Field(
        default_factory=lambda: [dict(col) for col in DEFAULT_DL_MATRIX_COLUMNS]
    )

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
            raise InvalidInputError("Matrix name cannot be empty")
        return v.strip()

    def _prepare_save_data(self) -> Dict[str, Any]:
        data = super()._prepare_save_data()
        if data.get("notebook"):
            data["notebook"] = ensure_record_id(str(data["notebook"]))
        return data

    def parsed_columns(self) -> List[MatrixColumn]:
        return [
            MatrixColumn.model_validate(col)
            for col in (self.columns or [])
            if isinstance(col, dict) and col.get("key")
        ]

    @classmethod
    async def get_by_notebook(cls, notebook_id: str) -> List["LiteratureMatrix"]:
        try:
            rows = await repo_query(
                "SELECT * FROM literature_matrix WHERE notebook = $notebook ORDER BY created DESC",
                {"notebook": ensure_record_id(notebook_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching literature matrices for {notebook_id}: {e}")
            raise DatabaseOperationError(
                f"Failed to fetch literature matrices: {e}"
            ) from e


class MatrixCell(ObjectModel):
    table_name: ClassVar[str] = "matrix_cell"
    nullable_fields: ClassVar[set[str]] = {"evidence", "error_message"}

    matrix: str
    source: str
    column_key: str
    value: str = ""
    evidence: Optional[str] = None
    is_manual: bool = False
    status: str = "completed"
    error_message: Optional[str] = None

    @field_validator("id", "matrix", "source", mode="before")
    @classmethod
    def coerce_record_id(cls, value: Any) -> Any:
        if isinstance(value, RecordID):
            return str(value)
        return value

    def _prepare_save_data(self) -> Dict[str, Any]:
        data = super()._prepare_save_data()
        if data.get("matrix"):
            data["matrix"] = ensure_record_id(str(data["matrix"]))
        if data.get("source"):
            data["source"] = ensure_record_id(str(data["source"]))
        return data

    @classmethod
    async def get_by_matrix(cls, matrix_id: str) -> List["MatrixCell"]:
        try:
            rows = await repo_query(
                "SELECT * FROM matrix_cell WHERE matrix = $matrix",
                {"matrix": ensure_record_id(matrix_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(f"Error fetching matrix cells for {matrix_id}: {e}")
            raise DatabaseOperationError(f"Failed to fetch matrix cells: {e}") from e

    @classmethod
    async def get_cell(
        cls, matrix_id: str, source_id: str, column_key: str
    ) -> Optional["MatrixCell"]:
        try:
            rows = await repo_query(
                """
                SELECT * FROM matrix_cell
                WHERE matrix = $matrix AND source = $source AND column_key = $column_key
                LIMIT 1
                """,
                {
                    "matrix": ensure_record_id(matrix_id),
                    "source": ensure_record_id(source_id),
                    "column_key": column_key,
                },
            )
            return cls(**rows[0]) if rows else None
        except Exception as e:
            logger.error(f"Error fetching matrix cell: {e}")
            raise DatabaseOperationError(f"Failed to fetch matrix cell: {e}") from e

    @classmethod
    async def upsert_cell(
        cls,
        matrix_id: str,
        source_id: str,
        column_key: str,
        value: str,
        evidence: Optional[str] = None,
        is_manual: bool = False,
        status: str = "completed",
        error_message: Optional[str] = None,
        respect_manual: bool = True,
    ) -> "MatrixCell":
        existing = await cls.get_cell(matrix_id, source_id, column_key)
        if existing:
            if respect_manual and existing.is_manual and not is_manual:
                return existing
            existing.value = value
            existing.evidence = evidence
            existing.is_manual = is_manual
            existing.status = status
            existing.error_message = error_message
            await existing.save()
            return existing

        cell = cls(
            matrix=matrix_id,
            source=source_id,
            column_key=column_key,
            value=value,
            evidence=evidence,
            is_manual=is_manual,
            status=status,
            error_message=error_message,
        )
        await cell.save()
        return cell
