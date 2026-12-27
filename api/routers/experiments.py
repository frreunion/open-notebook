from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Query, Request
from loguru import logger
from pydantic import BaseModel, Field

from api.routers._references import body_reference
from open_notebook.domain.experiment import (
    ExperimentGroup,
    ExperimentRun,
    MetricDefinition,
)
from open_notebook.domain.notebook import Note, Notebook, Source
from open_notebook.domain.paper_meta import PaperMetadata
from open_notebook.exceptions import (
    InvalidInputError,
    OpenNotebookError,
)
from open_notebook.graphs.experiment_extract import (
    ExtractedBaseline,
    draft_experiment_analysis,
    extract_baseline_from_source,
)
from open_notebook.services.experiment_export import (
    generate_csv_export,
    generate_latex_table,
    generate_markdown_table,
    generate_python_ingest_snippet,
    parse_runs_csv_or_json,
)
from open_notebook.utils.url_validation import validate_url

router = APIRouter()


class ExperimentGroupCreateRequest(BaseModel):
    notebook_id: str
    name: str
    description: Optional[str] = None
    primary_metrics: List[MetricDefinition] = Field(default_factory=list)
    ablation_factors: List[str] = Field(default_factory=list)


class ExperimentGroupUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    primary_metrics: Optional[List[MetricDefinition]] = None
    ablation_factors: Optional[List[str]] = None


class ExperimentGroupResponse(BaseModel):
    id: str
    notebook: str
    name: str
    description: Optional[str] = None
    primary_metrics: List[Dict[str, Any]] = Field(default_factory=list)
    ablation_factors: List[str] = Field(default_factory=list)
    created: Optional[str] = None
    updated: Optional[str] = None


class ExperimentRunCreateRequest(BaseModel):
    group_id: str
    notebook_id: str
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


class ExperimentRunUpdateRequest(BaseModel):
    group_id: Optional[str] = None
    name: Optional[str] = None
    run_type: Optional[str] = None
    status: Optional[str] = None
    is_paper_reported: Optional[bool] = None
    model_name: Optional[str] = None
    dataset: Optional[str] = None
    hyperparams: Optional[Dict[str, Any]] = None
    ablation_flags: Optional[Dict[str, bool]] = None
    seed: Optional[int] = None
    hardware: Optional[str] = None
    compute_cost: Optional[Dict[str, Any]] = None
    repo_url: Optional[str] = None
    git_commit: Optional[str] = None
    run_command: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None
    reported_metrics: Optional[Dict[str, Any]] = None
    hypothesis: Optional[str] = None
    notes: Optional[str] = None
    artifacts: Optional[List[Dict[str, Any]]] = None
    source_refs: Optional[List[str]] = None
    parent_run: Optional[str] = None


class ExperimentRunResponse(BaseModel):
    id: str
    group: str
    notebook: str
    name: str
    run_type: str
    status: str
    is_paper_reported: bool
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
    metric_deltas: Dict[str, float] = Field(default_factory=dict)
    hypothesis: Optional[str] = None
    notes: Optional[str] = None
    artifacts: List[Dict[str, Any]] = Field(default_factory=list)
    source_refs: List[str] = Field(default_factory=list)
    parent_run: Optional[str] = None
    created: Optional[str] = None
    updated: Optional[str] = None


class ImportRunsRequest(BaseModel):
    group_id: str
    notebook_id: str
    format: Literal["csv", "json"] = "csv"
    content: str


class ExtractBaselineRequest(BaseModel):
    source_id: str
    group_id: Optional[str] = None
    notebook_id: Optional[str] = None
    create_records: bool = False
    model_id: Optional[str] = None


class ExtractBaselineResponse(BaseModel):
    extracted: ExtractedBaseline
    paper_run: Optional[ExperimentRunResponse] = None
    planned_run: Optional[ExperimentRunResponse] = None


class ExportExperimentsRequest(BaseModel):
    run_ids: List[str]
    group_id: Optional[str] = None
    format: Literal["latex", "markdown", "csv"] = "latex"
    metric_columns: Optional[List[str]] = None
    include_ablation: bool = True
    include_compute: bool = False
    highlight_best: bool = True
    two_column: bool = False
    caption: Optional[str] = None
    label: Optional[str] = None


class ExportExperimentsResponse(BaseModel):
    format: str
    content: str


class DraftAnalysisRequest(BaseModel):
    run_ids: List[str]
    group_id: Optional[str] = None
    notebook_id: Optional[str] = None
    section_type: Literal["setup", "main_results", "ablation"] = "main_results"
    language: str = "en"
    save_as_note: bool = False
    model_id: Optional[str] = None


class DraftAnalysisResponse(BaseModel):
    draft: str
    note_id: Optional[str] = None


def _group_to_response(group: ExperimentGroup) -> ExperimentGroupResponse:
    return ExperimentGroupResponse(
        id=str(group.id or ""),
        notebook=str(group.notebook),
        name=group.name,
        description=group.description,
        primary_metrics=group.primary_metrics or [],
        ablation_factors=group.ablation_factors or [],
        created=str(group.created) if group.created else None,
        updated=str(group.updated) if group.updated else None,
    )


def _run_to_response(run: ExperimentRun) -> ExperimentRunResponse:
    return ExperimentRunResponse(
        id=str(run.id or ""),
        group=str(run.group),
        notebook=str(run.notebook),
        name=run.name,
        run_type=run.run_type,
        status=run.status,
        is_paper_reported=bool(run.is_paper_reported),
        model_name=run.model_name,
        dataset=run.dataset,
        hyperparams=run.hyperparams or {},
        ablation_flags=run.ablation_flags or {},
        seed=run.seed,
        hardware=run.hardware,
        compute_cost=run.compute_cost or {},
        repo_url=run.repo_url,
        git_commit=run.git_commit,
        run_command=run.run_command,
        metrics=run.metrics or {},
        reported_metrics=run.reported_metrics or {},
        metric_deltas=run.metric_deltas(),
        hypothesis=run.hypothesis,
        notes=run.notes,
        artifacts=run.artifacts or [],
        source_refs=run.source_refs or [],
        parent_run=str(run.parent_run) if run.parent_run else None,
        created=str(run.created) if run.created else None,
        updated=str(run.updated) if run.updated else None,
    )


async def _validate_optional_url(url: Optional[str]) -> None:
    if not url or not url.strip():
        return
    try:
        await validate_url(url, "experiment_run")
    except ValueError as e:
        raise InvalidInputError(str(e)) from e


async def _load_source_bib_keys(runs: List[ExperimentRun]) -> Dict[str, str]:
    source_ids = list({ref for r in runs for ref in (r.source_refs or []) if ref})
    if not source_ids:
        return {}
    try:
        meta_map = await PaperMetadata.get_for_sources(source_ids)
        return {sid: meta.bib_key for sid, meta in meta_map.items() if meta.bib_key}
    except Exception:
        return {}


@router.get("/experiments/groups", response_model=List[ExperimentGroupResponse])
async def list_experiment_groups(
    notebook_id: Optional[str] = Query(None, description="Filter by notebook ID"),
):
    try:
        if notebook_id:
            groups = await ExperimentGroup.get_by_notebook(notebook_id)
        else:
            groups = await ExperimentGroup.get_all(order_by="updated desc")
        return [_group_to_response(g) for g in groups]
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error listing experiment groups: {e}")
        raise OpenNotebookError("Failed to list experiment groups") from e


@router.post("/experiments/groups", response_model=ExperimentGroupResponse)
async def create_experiment_group(payload: ExperimentGroupCreateRequest):
    try:
        nb = await body_reference(Notebook.get(payload.notebook_id))
        if not nb:
            raise InvalidInputError("Notebook not found")
        group = ExperimentGroup(
            notebook=str(nb.id or payload.notebook_id),
            name=payload.name,
            description=payload.description,
            primary_metrics=[m.model_dump() for m in payload.primary_metrics],
            ablation_factors=payload.ablation_factors,
        )
        await group.save()
        return _group_to_response(group)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error creating experiment group: {e}")
        raise OpenNotebookError("Failed to create experiment group") from e


@router.get("/experiments/groups/{group_id}", response_model=ExperimentGroupResponse)
async def get_experiment_group(group_id: str):
    try:
        group = await ExperimentGroup.get(group_id)
        return _group_to_response(group)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error fetching experiment group {group_id}: {e}")
        raise OpenNotebookError("Failed to fetch experiment group") from e


@router.put("/experiments/groups/{group_id}", response_model=ExperimentGroupResponse)
async def update_experiment_group(group_id: str, payload: ExperimentGroupUpdateRequest):
    try:
        group = await ExperimentGroup.get(group_id)
        if payload.name is not None:
            group.name = payload.name
        if "description" in payload.model_fields_set:
            group.description = payload.description
        if payload.primary_metrics is not None:
            group.primary_metrics = [m.model_dump() for m in payload.primary_metrics]
        if payload.ablation_factors is not None:
            group.ablation_factors = payload.ablation_factors
        await group.save()
        return _group_to_response(group)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error updating experiment group {group_id}: {e}")
        raise OpenNotebookError("Failed to update experiment group") from e


@router.delete("/experiments/groups/{group_id}")
async def delete_experiment_group(group_id: str):
    try:
        group = await ExperimentGroup.get(group_id)
        await group.delete()
        return {"deleted": True, "id": group_id}
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error deleting experiment group {group_id}: {e}")
        raise OpenNotebookError("Failed to delete experiment group") from e


@router.get("/experiments/groups/{group_id}/ingest-snippet")
async def get_ingest_snippet(group_id: str, request: Request):
    try:
        group = await ExperimentGroup.get(group_id)
        base_url = str(request.base_url).rstrip("/")
        snippet = generate_python_ingest_snippet(
            api_base_url=base_url,
            group_id=str(group.id or group_id),
            notebook_id=str(group.notebook),
        )
        return {"group_id": str(group.id or group_id), "snippet": snippet}
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error generating ingest snippet for {group_id}: {e}")
        raise OpenNotebookError("Failed to generate ingest snippet") from e


@router.get("/experiments/runs", response_model=List[ExperimentRunResponse])
async def list_experiment_runs(
    notebook_id: Optional[str] = Query(None),
    group_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    run_type: Optional[str] = Query(None),
):
    try:
        runs = await ExperimentRun.list_filtered(
            notebook_id=notebook_id,
            group_id=group_id,
            status=status,
            run_type=run_type,
        )
        return [_run_to_response(r) for r in runs]
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error listing experiment runs: {e}")
        raise OpenNotebookError("Failed to list experiment runs") from e


@router.post("/experiments/runs", response_model=ExperimentRunResponse)
async def create_experiment_run(payload: ExperimentRunCreateRequest):
    try:
        group = await body_reference(ExperimentGroup.get(payload.group_id))
        nb = await body_reference(Notebook.get(payload.notebook_id))
        await _validate_optional_url(payload.repo_url)
        run = ExperimentRun(
            group=str(group.id or payload.group_id),
            notebook=str(nb.id or payload.notebook_id),
            name=payload.name,
            run_type=payload.run_type,
            status=payload.status,
            is_paper_reported=payload.is_paper_reported,
            model_name=payload.model_name,
            dataset=payload.dataset,
            hyperparams=payload.hyperparams,
            ablation_flags=payload.ablation_flags,
            seed=payload.seed,
            hardware=payload.hardware,
            compute_cost=payload.compute_cost,
            repo_url=payload.repo_url,
            git_commit=payload.git_commit,
            run_command=payload.run_command,
            metrics=payload.metrics,
            reported_metrics=payload.reported_metrics,
            hypothesis=payload.hypothesis,
            notes=payload.notes,
            artifacts=payload.artifacts,
            source_refs=payload.source_refs,
            parent_run=payload.parent_run,
        )
        await run.save()
        await run.sync_relations()
        return _run_to_response(run)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error creating experiment run: {e}")
        raise OpenNotebookError("Failed to create experiment run") from e


@router.post("/experiments/runs/ingest", response_model=ExperimentRunResponse)
async def ingest_experiment_run(payload: ExperimentRunCreateRequest):
    """Lightweight webhook endpoint for training scripts to record finished runs."""
    return await create_experiment_run(payload)


@router.post("/experiments/runs/import", response_model=List[ExperimentRunResponse])
async def import_experiment_runs(payload: ImportRunsRequest):
    try:
        group = await body_reference(ExperimentGroup.get(payload.group_id))
        nb = await body_reference(Notebook.get(payload.notebook_id))
        parsed = parse_runs_csv_or_json(payload.content, payload.format)
        if not parsed:
            raise InvalidInputError("No valid rows found in import payload")
        created: List[ExperimentRunResponse] = []
        for item in parsed:
            await _validate_optional_url(item.get("repo_url"))
            run = ExperimentRun(
                group=str(group.id or payload.group_id),
                notebook=str(nb.id or payload.notebook_id),
                **item,
            )
            await run.save()
            created.append(_run_to_response(run))
        return created
    except OpenNotebookError:
        raise
    except ValueError as e:
        raise InvalidInputError(f"Malformed import payload: {e}") from e
    except Exception as e:
        logger.error(f"Error importing experiment runs: {e}")
        raise OpenNotebookError("Failed to import experiment runs") from e


@router.get("/experiments/runs/{run_id}", response_model=ExperimentRunResponse)
async def get_experiment_run(run_id: str):
    try:
        run = await ExperimentRun.get(run_id)
        return _run_to_response(run)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error fetching experiment run {run_id}: {e}")
        raise OpenNotebookError("Failed to fetch experiment run") from e


@router.put("/experiments/runs/{run_id}", response_model=ExperimentRunResponse)
async def update_experiment_run(run_id: str, payload: ExperimentRunUpdateRequest):
    try:
        run = await ExperimentRun.get(run_id)
        if payload.repo_url is not None:
            await _validate_optional_url(payload.repo_url)
        data = payload.model_dump(exclude_unset=True)
        if "group_id" in data:
            new_group_id = data.pop("group_id")
            if new_group_id:
                run.group = new_group_id
        for key, value in data.items():
            setattr(run, key, value)
        await run.save()
        if "source_refs" in data or "parent_run" in data:
            await run.sync_relations()
        return _run_to_response(run)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error updating experiment run {run_id}: {e}")
        raise OpenNotebookError("Failed to update experiment run") from e


@router.delete("/experiments/runs/{run_id}")
async def delete_experiment_run(run_id: str):
    try:
        run = await ExperimentRun.get(run_id)
        await run.delete()
        return {"deleted": True, "id": run_id}
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error deleting experiment run {run_id}: {e}")
        raise OpenNotebookError("Failed to delete experiment run") from e


@router.post("/experiments/runs/{run_id}/clone", response_model=ExperimentRunResponse)
async def clone_experiment_run(run_id: str):
    try:
        origin = await ExperimentRun.get(run_id)
        cloned = ExperimentRun(
            group=origin.group,
            notebook=origin.notebook,
            name=f"{origin.name} (copy)",
            run_type="reproduction" if origin.is_paper_reported else origin.run_type,
            status="planned",
            is_paper_reported=False,
            model_name=origin.model_name,
            dataset=origin.dataset,
            hyperparams=dict(origin.hyperparams or {}),
            ablation_flags=dict(origin.ablation_flags or {}),
            seed=origin.seed,
            hardware=origin.hardware,
            compute_cost=dict(origin.compute_cost or {}),
            repo_url=origin.repo_url,
            git_commit=origin.git_commit,
            run_command=origin.run_command,
            metrics={},
            reported_metrics=(
                dict(origin.reported_metrics or origin.metrics or {})
                if origin.is_paper_reported
                else dict(origin.reported_metrics or {})
            ),
            hypothesis=origin.hypothesis,
            notes=origin.notes,
            artifacts=[],
            source_refs=list(origin.source_refs or []),
            parent_run=str(origin.id),
        )
        await cloned.save()
        await cloned.sync_relations()
        return _run_to_response(cloned)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error cloning experiment run {run_id}: {e}")
        raise OpenNotebookError("Failed to clone experiment run") from e


@router.post("/experiments/extract-from-source", response_model=ExtractBaselineResponse)
async def extract_experiment_from_source(payload: ExtractBaselineRequest):
    try:
        source = await body_reference(Source.get(payload.source_id))
        if not source:
            raise InvalidInputError("Source not found")

        extracted = await extract_baseline_from_source(
            source, model_id=payload.model_id
        )

        paper_run_resp: Optional[ExperimentRunResponse] = None
        planned_run_resp: Optional[ExperimentRunResponse] = None
        if payload.create_records:
            if not payload.group_id or not payload.notebook_id:
                raise InvalidInputError(
                    "group_id and notebook_id are required when create_records=True"
                )
            group = await body_reference(ExperimentGroup.get(payload.group_id))
            nb = await body_reference(Notebook.get(payload.notebook_id))
            source_id = str(source.id or payload.source_id)
            label = extracted.model_name or source.title or "Paper Baseline"
            repo_url = extracted.code_urls[0] if extracted.code_urls else None
            if repo_url:
                try:
                    await validate_url(repo_url, "extracted_baseline")
                except ValueError:
                    repo_url = None
            notes_parts = []
            if extracted.notes:
                notes_parts.append(extracted.notes)
            if extracted.evidence_quotes:
                notes_parts.append(
                    "Evidence:\n"
                    + "\n".join(f"> {q}" for q in extracted.evidence_quotes)
                )
            notes_text = "\n\n".join(notes_parts) or None

            paper_run = ExperimentRun(
                group=str(group.id or payload.group_id),
                notebook=str(nb.id or payload.notebook_id),
                name=f"{label} (Paper)",
                run_type="baseline",
                status="completed",
                is_paper_reported=True,
                model_name=extracted.model_name,
                dataset=extracted.dataset,
                hyperparams=extracted.hyperparams,
                hardware=extracted.hardware,
                compute_cost=extracted.compute_cost,
                repo_url=repo_url,
                metrics={},
                reported_metrics=extracted.reported_metrics,
                notes=notes_text,
                source_refs=[source_id],
            )
            await paper_run.save()
            await paper_run.sync_relations()

            planned_run = ExperimentRun(
                group=str(group.id or payload.group_id),
                notebook=str(nb.id or payload.notebook_id),
                name=f"{label} (Repro)",
                run_type="reproduction",
                status="planned",
                is_paper_reported=False,
                model_name=extracted.model_name,
                dataset=extracted.dataset,
                hyperparams=dict(extracted.hyperparams),
                hardware=extracted.hardware,
                compute_cost={},
                repo_url=repo_url,
                metrics={},
                reported_metrics=dict(extracted.reported_metrics),
                hypothesis=f"Reproduce reported results from {source.title or source_id}",
                notes=notes_text,
                source_refs=[source_id],
                parent_run=str(paper_run.id),
            )
            await planned_run.save()
            await planned_run.sync_relations()

            paper_run_resp = _run_to_response(paper_run)
            planned_run_resp = _run_to_response(planned_run)

        return ExtractBaselineResponse(
            extracted=extracted,
            paper_run=paper_run_resp,
            planned_run=planned_run_resp,
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error extracting baseline from source {payload.source_id}: {e}")
        raise OpenNotebookError("Failed to extract baseline from source") from e


@router.post("/experiments/export", response_model=ExportExperimentsResponse)
async def export_experiments(payload: ExportExperimentsRequest):
    try:
        runs = [await body_reference(ExperimentRun.get(rid)) for rid in payload.run_ids]
        group = (
            await body_reference(ExperimentGroup.get(payload.group_id))
            if payload.group_id
            else None
        )
        if payload.format == "latex":
            bib_keys = await _load_source_bib_keys(runs)
            content = generate_latex_table(
                runs=runs,
                group=group,
                metric_columns=payload.metric_columns,
                include_ablation=payload.include_ablation,
                include_compute=payload.include_compute,
                highlight_best=payload.highlight_best,
                two_column=payload.two_column,
                caption=payload.caption,
                label=payload.label,
                source_bib_keys=bib_keys,
            )
        elif payload.format == "markdown":
            content = generate_markdown_table(
                runs=runs,
                group=group,
                metric_columns=payload.metric_columns,
                include_ablation=payload.include_ablation,
                include_compute=payload.include_compute,
            )
        else:
            content = generate_csv_export(
                runs=runs,
                group=group,
                metric_columns=payload.metric_columns,
                include_ablation=payload.include_ablation,
                include_compute=payload.include_compute,
            )
        return ExportExperimentsResponse(format=payload.format, content=content)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error exporting experiments: {e}")
        raise OpenNotebookError("Failed to export experiments") from e


@router.post("/experiments/draft-analysis", response_model=DraftAnalysisResponse)
async def generate_analysis_draft(payload: DraftAnalysisRequest):
    try:
        runs = [await body_reference(ExperimentRun.get(rid)) for rid in payload.run_ids]
        group = (
            await body_reference(ExperimentGroup.get(payload.group_id))
            if payload.group_id
            else None
        )
        bib_keys = await _load_source_bib_keys(runs)
        draft = await draft_experiment_analysis(
            runs=runs,
            group=group,
            section_type=payload.section_type,
            language=payload.language,
            source_bib_keys=bib_keys,
            model_id=payload.model_id,
        )
        note_id: Optional[str] = None
        if payload.save_as_note:
            nb_id = payload.notebook_id or (str(group.notebook) if group else None)
            if not nb_id and runs:
                nb_id = str(runs[0].notebook)
            title_prefix = {
                "setup": "Experimental Setup",
                "main_results": "Main Results",
                "ablation": "Ablation Study",
            }.get(payload.section_type, "Experiment Analysis")
            note = Note(
                title=f"{title_prefix} — {group.name if group else 'Draft'}",
                content=draft,
                note_type="ai",
            )
            await note.save()
            if nb_id:
                await note.add_to_notebook(nb_id)
            note_id = str(note.id or "")
        return DraftAnalysisResponse(draft=draft, note_id=note_id)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error drafting experiment analysis: {e}")
        raise OpenNotebookError("Failed to draft experiment analysis") from e
