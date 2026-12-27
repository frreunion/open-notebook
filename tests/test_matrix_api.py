from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from open_notebook.domain.matrix import LiteratureMatrix, MatrixCell
from open_notebook.services.matrix_export import (
    export_matrix_csv,
    export_matrix_latex,
    export_matrix_markdown,
)


@pytest.fixture
def client():
    from api.main import app

    return TestClient(app, raise_server_exceptions=False)


class TestMatrixExport:
    def test_exports_latex_markdown_csv(self):
        matrix = LiteratureMatrix(
            id="literature_matrix:1",
            notebook="notebook:1",
            name="LLM Survey",
            columns=[
                {
                    "key": "method",
                    "label": "Method",
                    "prompt_instruction": "method",
                    "data_type": "text",
                },
                {
                    "key": "key_results",
                    "label": "Results",
                    "prompt_instruction": "results",
                    "data_type": "metrics",
                },
            ],
        )
        cells = [
            MatrixCell(
                id="matrix_cell:1",
                matrix=matrix.id,
                source="source:s1",
                column_key="method",
                value="LoRA_rank 8",
            ),
            MatrixCell(
                id="matrix_cell:2",
                matrix=matrix.id,
                source="source:s1",
                column_key="key_results",
                value="85.2% on GSM8K",
            ),
        ]
        titles = {"source:s1": "Low-Rank Adaptation"}
        bibs = {"source:s1": "hu2021lora"}

        latex = export_matrix_latex(matrix, cells, titles, bibs)
        assert r"Low-Rank Adaptation~\cite{hu2021lora}" in latex
        assert r"LoRA\_rank 8" in latex
        assert r"85.2\% on GSM8K" in latex

        md = export_matrix_markdown(matrix, cells, titles)
        assert "| Paper | Method | Results |" in md
        assert "LoRA_rank 8" in md

        csv_text = export_matrix_csv(matrix, cells, titles)
        assert "source_id,paper,Method,Results" in csv_text


class TestMatrixApi:
    def test_manual_cell_update_sets_is_manual(self, client):
        matrix = LiteratureMatrix(
            id="literature_matrix:1", notebook="notebook:1", name="Test"
        )
        src = SimpleNamespace(id="source:s1", title="Paper 1")
        cell = MatrixCell(
            id="matrix_cell:1",
            matrix="literature_matrix:1",
            source="source:s1",
            column_key="problem",
            value="Manual value",
            is_manual=True,
            status="completed",
        )
        with (
            patch(
                "api.routers.matrix.LiteratureMatrix.get",
                new=AsyncMock(return_value=matrix),
            ),
            patch("api.routers.matrix.Source.get", new=AsyncMock(return_value=src)),
            patch(
                "api.routers.matrix.MatrixCell.upsert_cell",
                new=AsyncMock(return_value=cell),
            ) as mock_upsert,
        ):
            res = client.put(
                "/api/matrices/literature_matrix:1/cells",
                json={
                    "source_id": "source:s1",
                    "column_key": "problem",
                    "value": "Manual value",
                },
            )
        assert res.status_code == 200
        assert res.json()["is_manual"] is True
        mock_upsert.assert_awaited_once()

    def test_extract_async_queues_command(self, client):
        matrix = LiteratureMatrix(
            id="literature_matrix:1", notebook="notebook:1", name="Test"
        )
        with (
            patch(
                "api.routers.matrix.LiteratureMatrix.get",
                new=AsyncMock(return_value=matrix),
            ),
            patch(
                "api.routers.matrix.CommandService.submit_command_job",
                new=AsyncMock(return_value="command:m1"),
            ),
        ):
            res = client.post(
                "/api/matrices/literature_matrix:1/extract",
                json={"source_ids": ["source:s1"], "async_processing": True},
            )
        assert res.status_code == 200
        assert res.json()["command_id"] == "command:m1"
        assert res.json()["status"] == "queued"
