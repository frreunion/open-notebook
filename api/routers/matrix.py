from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Query
from loguru import logger
from pydantic import BaseModel, Field

from api.command_service import CommandService
from api.routers._references import body_reference
from commands.matrix_commands import MatrixExtractionInput
from open_notebook.domain.matrix import (
    DEFAULT_DL_MATRIX_COLUMNS,
    LiteratureMatrix,
    MatrixCell,
    MatrixColumn,
)
from open_notebook.domain.notebook import Note, Notebook, Source
from open_notebook.domain.paper_meta import PaperMetadata
from open_notebook.exceptions import (
    InvalidInputError,
    NotFoundError,
    OpenNotebookError,
)
from open_notebook.graphs.matrix_extract import (
    draft_related_work,
    extract_matrix_row,
)
from open_notebook.services.matrix_export import (
    export_matrix_csv,
    export_matrix_latex,
    export_matrix_markdown,
)

router = APIRouter()


class MatrixCreateRequest(BaseModel):
    notebook_id: str
    name: str
    description: Optional[str] = None
    columns: Optional[List[MatrixColumn]] = None


class MatrixUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    columns: Optional[List[MatrixColumn]] = None


class MatrixCellResponse(BaseModel):
    id: str
    matrix: str
    source: str
    column_key: str
    value: str
    evidence: Optional[str] = None
    is_manual: bool
    status: str
    error_message: Optional[str] = None
    updated: Optional[str] = None


class MatrixResponse(BaseModel):
    id: str
    notebook: str
    name: str
    description: Optional[str] = None
    columns: List[Dict[str, Any]] = Field(default_factory=list)
    created: Optional[str] = None
    updated: Optional[str] = None


class MatrixDetailResponse(MatrixResponse):
    cells: List[MatrixCellResponse] = Field(default_factory=list)


class MatrixCellUpdateRequest(BaseModel):
    source_id: str
    column_key: str
    value: str
    evidence: Optional[str] = None


class MatrixExtractRequest(BaseModel):
    source_ids: List[str]
    column_keys: Optional[List[str]] = None
    overwrite_manual: bool = False
    async_processing: bool = True
    model_id: Optional[str] = None


class MatrixExtractResponse(BaseModel):
    matrix_id: str
    command_id: Optional[str] = None
    status: str
    cells: List[MatrixCellResponse] = Field(default_factory=list)


class MatrixExportRequest(BaseModel):
    format: Literal["latex", "markdown", "csv"] = "latex"
    source_ids: Optional[List[str]] = None
    column_keys: Optional[List[str]] = None
    two_column: bool = True


class MatrixExportResponse(BaseModel):
    format: str
    content: str


class RelatedWorkRequest(BaseModel):
    research_topic: str
    key_differences: str
    source_ids: Optional[List[str]] = None
    language: str = "en"
    save_as_note: bool = False
    model_id: Optional[str] = None


class RelatedWorkResponse(BaseModel):
    draft: str
    bibtex: str
    note_id: Optional[str] = None


def _matrix_to_response(matrix: LiteratureMatrix) -> MatrixResponse:
    return MatrixResponse(
        id=str(matrix.id or ""),
        notebook=str(matrix.notebook),
        name=matrix.name,
        description=matrix.description,
        columns=matrix.columns or [],
        created=str(matrix.created) if matrix.created else None,
        updated=str(matrix.updated) if matrix.updated else None,
    )


def _cell_to_response(cell: MatrixCell) -> MatrixCellResponse:
    return MatrixCellResponse(
        id=str(cell.id or ""),
        matrix=str(cell.matrix),
        source=str(cell.source),
        column_key=cell.column_key,
        value=cell.value,
        evidence=cell.evidence,
        is_manual=bool(cell.is_manual),
        status=cell.status,
        error_message=cell.error_message,
        updated=str(cell.updated) if cell.updated else None,
    )


async def _load_sources_info(
    notebook_id: str, source_ids: Optional[List[str]] = None
) -> tuple[Dict[str, str], Dict[str, str], Dict[str, Dict[str, Any]], str]:
    nb = await Notebook.get(notebook_id)
    nb_sources = await nb.get_sources() if nb else []
    allowed = set(source_ids) if source_ids else None

    source_titles: Dict[str, str] = {}
    selected_ids: List[str] = []
    for src in nb_sources:
        sid = str(src.id or "")
        if not sid:
            continue
        if allowed is not None and sid not in allowed:
            continue
        source_titles[sid] = src.title or sid
        selected_ids.append(sid)

    if allowed is not None:
        for sid in source_ids or []:
            if sid not in source_titles:
                try:
                    src = await Source.get(sid)
                    source_titles[str(src.id or sid)] = src.title or sid
                    selected_ids.append(str(src.id or sid))
                except NotFoundError:
                    continue

    meta_map: Dict[str, PaperMetadata] = {}
    if selected_ids:
        try:
            meta_map = await PaperMetadata.get_for_sources(selected_ids)
        except Exception:
            meta_map = {}

    bib_keys = {sid: m.bib_key for sid, m in meta_map.items() if m.bib_key}
    sources_meta = {
        sid: {
            "title": source_titles.get(sid, sid),
            "year": meta_map[sid].year if sid in meta_map else None,
            "bib_key": bib_keys.get(sid),
        }
        for sid in selected_ids
    }
    bibtex = "\n\n".join(
        m.bibtex.strip()
        for sid, m in meta_map.items()
        if sid in source_titles and m.bibtex
    )
    return source_titles, bib_keys, sources_meta, bibtex


@router.get("/matrices", response_model=List[MatrixResponse])
async def list_matrices(notebook_id: str = Query(..., description="Notebook ID")):
    try:
        matrices = await LiteratureMatrix.get_by_notebook(notebook_id)
        return [_matrix_to_response(m) for m in matrices]
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error listing matrices for {notebook_id}: {e}")
        raise OpenNotebookError("Failed to list literature matrices") from e


@router.post("/matrices", response_model=MatrixDetailResponse)
async def create_matrix(payload: MatrixCreateRequest):
    try:
        nb = await body_reference(Notebook.get(payload.notebook_id))
        if not nb:
            raise InvalidInputError("Notebook not found")
        cols = (
            [c.model_dump() for c in payload.columns]
            if payload.columns
            else [dict(col) for col in DEFAULT_DL_MATRIX_COLUMNS]
        )
        matrix = LiteratureMatrix(
            notebook=str(nb.id or payload.notebook_id),
            name=payload.name,
            description=payload.description,
            columns=cols,
        )
        await matrix.save()
        return MatrixDetailResponse(
            **_matrix_to_response(matrix).model_dump(), cells=[]
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error creating literature matrix: {e}")
        raise OpenNotebookError("Failed to create literature matrix") from e


@router.get("/matrices/{matrix_id}", response_model=MatrixDetailResponse)
async def get_matrix(matrix_id: str):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        cells = await MatrixCell.get_by_matrix(str(matrix.id or matrix_id))
        return MatrixDetailResponse(
            **_matrix_to_response(matrix).model_dump(),
            cells=[_cell_to_response(c) for c in cells],
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error fetching literature matrix {matrix_id}: {e}")
        raise OpenNotebookError("Failed to fetch literature matrix") from e


@router.put("/matrices/{matrix_id}", response_model=MatrixResponse)
async def update_matrix(matrix_id: str, payload: MatrixUpdateRequest):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        if payload.name is not None:
            matrix.name = payload.name
        if "description" in payload.model_fields_set:
            matrix.description = payload.description
        if payload.columns is not None:
            matrix.columns = [c.model_dump() for c in payload.columns]
        await matrix.save()
        return _matrix_to_response(matrix)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error updating literature matrix {matrix_id}: {e}")
        raise OpenNotebookError("Failed to update literature matrix") from e


@router.delete("/matrices/{matrix_id}")
async def delete_matrix(matrix_id: str):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        await matrix.delete()
        return {"deleted": True, "id": matrix_id}
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error deleting literature matrix {matrix_id}: {e}")
        raise OpenNotebookError("Failed to delete literature matrix") from e


@router.put("/matrices/{matrix_id}/cells", response_model=MatrixCellResponse)
async def update_matrix_cell(matrix_id: str, payload: MatrixCellUpdateRequest):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        await body_reference(Source.get(payload.source_id))
        cell = await MatrixCell.upsert_cell(
            matrix_id=str(matrix.id or matrix_id),
            source_id=payload.source_id,
            column_key=payload.column_key,
            value=payload.value,
            evidence=payload.evidence,
            is_manual=True,
            status="completed",
            error_message=None,
            respect_manual=False,
        )
        return _cell_to_response(cell)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error updating matrix cell in {matrix_id}: {e}")
        raise OpenNotebookError("Failed to update matrix cell") from e


@router.post("/matrices/{matrix_id}/extract", response_model=MatrixExtractResponse)
async def extract_matrix_cells(matrix_id: str, payload: MatrixExtractRequest):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        if not payload.source_ids:
            raise InvalidInputError("Select at least one source to extract")

        if payload.async_processing:
            import commands.matrix_commands  # noqa: F401

            cmd_input = MatrixExtractionInput(
                matrix_id=str(matrix.id or matrix_id),
                source_ids=payload.source_ids,
                column_keys=payload.column_keys,
                overwrite_manual=payload.overwrite_manual,
                model_id=payload.model_id,
            )
            command_id = await CommandService.submit_command_job(
                "open_notebook",
                "extract_matrix_cells",
                cmd_input.model_dump(),
            )
            return MatrixExtractResponse(
                matrix_id=str(matrix.id or matrix_id),
                command_id=str(command_id),
                status="queued",
                cells=[],
            )

        columns = matrix.parsed_columns()
        if payload.column_keys:
            allowed = set(payload.column_keys)
            columns = [c for c in columns if c.key in allowed]

        updated_cells: List[MatrixCell] = []
        for source_id in payload.source_ids:
            source = await body_reference(Source.get(source_id))
            extracted = await extract_matrix_row(
                source, columns, model_id=payload.model_id
            )
            for col in columns:
                item = extracted.get(col.key) or {"value": "Not stated", "evidence": ""}
                cell = await MatrixCell.upsert_cell(
                    matrix_id=str(matrix.id or matrix_id),
                    source_id=str(source.id or source_id),
                    column_key=col.key,
                    value=item.get("value", "Not stated"),
                    evidence=item.get("evidence") or None,
                    is_manual=False,
                    status="completed",
                    error_message=None,
                    respect_manual=not payload.overwrite_manual,
                )
                updated_cells.append(cell)

        return MatrixExtractResponse(
            matrix_id=str(matrix.id or matrix_id),
            command_id=None,
            status="completed",
            cells=[_cell_to_response(c) for c in updated_cells],
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error extracting matrix cells for {matrix_id}: {e}")
        raise OpenNotebookError("Failed to extract matrix cells") from e


@router.post("/matrices/{matrix_id}/export", response_model=MatrixExportResponse)
async def export_matrix(matrix_id: str, payload: MatrixExportRequest):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        cells = await MatrixCell.get_by_matrix(str(matrix.id or matrix_id))
        source_titles, bib_keys, _, _ = await _load_sources_info(
            str(matrix.notebook), payload.source_ids
        )
        if payload.format == "latex":
            content = export_matrix_latex(
                matrix=matrix,
                cells=cells,
                source_titles=source_titles,
                source_bib_keys=bib_keys,
                column_keys=payload.column_keys,
                two_column=payload.two_column,
            )
        elif payload.format == "markdown":
            content = export_matrix_markdown(
                matrix=matrix,
                cells=cells,
                source_titles=source_titles,
                column_keys=payload.column_keys,
            )
        else:
            content = export_matrix_csv(
                matrix=matrix,
                cells=cells,
                source_titles=source_titles,
                column_keys=payload.column_keys,
            )
        return MatrixExportResponse(format=payload.format, content=content)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error exporting matrix {matrix_id}: {e}")
        raise OpenNotebookError("Failed to export literature matrix") from e


@router.post("/matrices/{matrix_id}/related-work", response_model=RelatedWorkResponse)
async def generate_related_work(matrix_id: str, payload: RelatedWorkRequest):
    try:
        matrix = await LiteratureMatrix.get(matrix_id)
        cells = await MatrixCell.get_by_matrix(str(matrix.id or matrix_id))
        _, _, sources_meta, bibtex = await _load_sources_info(
            str(matrix.notebook), payload.source_ids
        )
        cells_by_source: Dict[str, List[MatrixCell]] = {}
        allowed = set(payload.source_ids) if payload.source_ids else None
        for cell in cells:
            sid = str(cell.source)
            if allowed is not None and sid not in allowed:
                continue
            cells_by_source.setdefault(sid, []).append(cell)

        draft = await draft_related_work(
            matrix=matrix,
            cells_by_source=cells_by_source,
            sources_meta=sources_meta,
            research_topic=payload.research_topic,
            key_differences=payload.key_differences,
            language=payload.language,
            model_id=payload.model_id,
        )

        note_id: Optional[str] = None
        if payload.save_as_note:
            note = Note(
                title=f"Related Work — {matrix.name}",
                content=draft,
                note_type="ai",
            )
            await note.save()
            await note.add_to_notebook(str(matrix.notebook))
            note_id = str(note.id or "")

        return RelatedWorkResponse(draft=draft, bibtex=bibtex, note_id=note_id)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error generating Related Work for matrix {matrix_id}: {e}")
        raise OpenNotebookError("Failed to generate Related Work draft") from e
