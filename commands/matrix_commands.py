from __future__ import annotations

from typing import List, Optional

from loguru import logger
from surreal_commands import CommandInput, CommandOutput, command

from open_notebook.domain.matrix import LiteratureMatrix, MatrixCell
from open_notebook.domain.notebook import Source
from open_notebook.exceptions import (
    ConfigurationError,
    NotFoundError,
    QuotaExceededError,
)
from open_notebook.graphs.matrix_extract import extract_matrix_row


class MatrixExtractionInput(CommandInput):
    matrix_id: str
    source_ids: List[str]
    column_keys: Optional[List[str]] = None
    overwrite_manual: bool = False
    model_id: Optional[str] = None


class MatrixExtractionOutput(CommandOutput):
    success: bool
    matrix_id: str
    processed_sources: int = 0
    cells_updated: int = 0
    error_message: Optional[str] = None


@command(
    "extract_matrix_cells",
    app="open_notebook",
    retry={
        "max_attempts": 3,
        "wait_strategy": "exponential_jitter",
        "wait_min": 2,
        "wait_max": 30,
        "stop_on": [
            ValueError,
            ConfigurationError,
            NotFoundError,
            QuotaExceededError,
        ],
    },
)
async def extract_matrix_cells_command(
    input_data: MatrixExtractionInput,
) -> MatrixExtractionOutput:
    """Background worker command to populate literature matrix cells for multiple sources."""
    try:
        matrix = await LiteratureMatrix.get(input_data.matrix_id)
        columns = matrix.parsed_columns()
        if input_data.column_keys:
            allowed = set(input_data.column_keys)
            columns = [c for c in columns if c.key in allowed]

        if not columns:
            return MatrixExtractionOutput(
                success=True,
                matrix_id=input_data.matrix_id,
                processed_sources=0,
                cells_updated=0,
            )

        processed = 0
        updated = 0
        for source_id in input_data.source_ids:
            try:
                source = await Source.get(source_id)
                extracted = await extract_matrix_row(
                    source, columns, model_id=input_data.model_id
                )
                for col in columns:
                    item = extracted.get(col.key) or {
                        "value": "Not stated",
                        "evidence": "",
                    }
                    await MatrixCell.upsert_cell(
                        matrix_id=str(matrix.id or input_data.matrix_id),
                        source_id=str(source.id or source_id),
                        column_key=col.key,
                        value=item.get("value", "Not stated"),
                        evidence=item.get("evidence") or None,
                        is_manual=False,
                        status="completed",
                        error_message=None,
                        respect_manual=not input_data.overwrite_manual,
                    )
                    updated += 1
                processed += 1
            except (ConfigurationError, QuotaExceededError):
                raise
            except Exception as src_err:
                logger.warning(
                    f"Matrix extraction failed for source {source_id} in matrix {input_data.matrix_id}: {src_err}"
                )
                for col in columns:
                    await MatrixCell.upsert_cell(
                        matrix_id=str(matrix.id or input_data.matrix_id),
                        source_id=source_id,
                        column_key=col.key,
                        value="",
                        evidence=None,
                        is_manual=False,
                        status="failed",
                        error_message=str(src_err)[:240],
                        respect_manual=True,
                    )

        return MatrixExtractionOutput(
            success=True,
            matrix_id=input_data.matrix_id,
            processed_sources=processed,
            cells_updated=updated,
        )
    except (ValueError, ConfigurationError, NotFoundError, QuotaExceededError):
        raise
    except Exception as e:
        logger.error(
            f"Matrix extraction command failed for {input_data.matrix_id}: {e}"
        )
        return MatrixExtractionOutput(
            success=False,
            matrix_id=input_data.matrix_id,
            error_message=str(e),
        )
