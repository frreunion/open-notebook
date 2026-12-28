from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from open_notebook.domain.experiment import (
    ExperimentGroup,
    ExperimentRun,
    compute_metric_deltas,
)
from open_notebook.services.experiment_export import (
    escape_latex,
    generate_latex_table,
    generate_markdown_table,
    parse_runs_csv_or_json,
)
from open_notebook.utils.context_builder import build_notebook_context


@pytest.fixture
def client():
    from api.main import app

    return TestClient(app, raise_server_exceptions=False)


class TestExperimentHelpers:
    def test_compute_metric_deltas(self):
        deltas = compute_metric_deltas(
            {"Acc": 83.4, "Loss": 0.42, "Note": "ok"},
            {"Acc": 83.0, "Loss": 0.45, "Note": "paper"},
        )
        assert deltas == {"Acc": 0.4, "Loss": -0.03}

    def test_escape_latex(self):
        assert escape_latex("ViT_B & 100% #1") == r"ViT\_B \& 100\% \#1"

    def test_generate_latex_table_highlights_best_and_second(self):
        group = ExperimentGroup(
            id="experiment_group:1",
            notebook="notebook:1",
            name="Main Results",
            primary_metrics=[
                {"name": "Acc", "higher_is_better": True, "decimals": 1},
                {"name": "Loss", "higher_is_better": False, "decimals": 2},
            ],
            ablation_factors=["LoRA"],
        )
        r1 = ExperimentRun(
            id="experiment_run:1",
            group=group.id,
            notebook="notebook:1",
            name="Baseline_A",
            is_paper_reported=True,
            reported_metrics={"Acc": 80.0, "Loss": 0.50},
            ablation_flags={"LoRA": False},
            source_refs=["source:s1"],
        )
        r2 = ExperimentRun(
            id="experiment_run:2",
            group=group.id,
            notebook="notebook:1",
            name="Variant_B",
            metrics={"Acc": 82.5, "Loss": 0.45},
            ablation_flags={"LoRA": True},
        )
        r3 = ExperimentRun(
            id="experiment_run:3",
            group=group.id,
            notebook="notebook:1",
            name="Ours",
            metrics={"Acc": 85.0, "Loss": 0.35},
            ablation_flags={"LoRA": True},
        )
        latex = generate_latex_table(
            [r1, r2, r3],
            group=group,
            source_bib_keys={"source:s1": "smith2025base"},
            two_column=True,
        )
        assert r"\begin{table*}[t]" in latex
        assert r"\toprule" in latex
        assert r"Baseline\_A~\cite{smith2025base}" in latex
        assert r"\checkmark" in latex
        assert r"\textbf{85.0}" in latex
        assert r"\underline{82.5}" in latex
        assert r"\textbf{0.35}" in latex
        assert r"\underline{0.45}" in latex

    def test_generate_markdown_table(self):
        run = ExperimentRun(
            id="experiment_run:1",
            group="experiment_group:1",
            notebook="notebook:1",
            name="Run 1",
            model_name="ResNet-50",
            metrics={"Acc": 76.5},
        )
        md = generate_markdown_table([run])
        assert "| Run |" in md
        assert "ResNet-50" in md
        assert "76.50" in md

    def test_parse_runs_csv_and_json(self):
        csv_text = "name,model,dataset,lr,batch_size,Acc,Loss\nexp1,ViT-B,ImageNet,0.0003,64,83.4,0.41"
        rows = parse_runs_csv_or_json(csv_text, "csv")
        assert len(rows) == 1
        assert rows[0]["name"] == "exp1"
        assert rows[0]["model_name"] == "ViT-B"
        assert rows[0]["hyperparams"]["lr"] == 0.0003
        assert rows[0]["metrics"] == {"Acc": 83.4, "Loss": 0.41}

        json_rows = parse_runs_csv_or_json(
            '[{"name": "exp2", "Acc": 85.1, "epochs": 5}]', "json"
        )
        assert json_rows[0]["metrics"] == {"Acc": 85.1}
        assert json_rows[0]["hyperparams"]["epochs"] == 5


@pytest.mark.asyncio
async def test_build_notebook_context_includes_experiments_when_selected():
    from open_notebook.domain.notebook import Notebook

    nb = Notebook(id="notebook:1", name="DL", description="")
    run = ExperimentRun(
        id="experiment_run:r1",
        group="experiment_group:g1",
        notebook="notebook:1",
        name="Ablation 1",
        metrics={"Acc": 88.2},
    )
    with patch(
        "open_notebook.domain.experiment.ExperimentRun.get",
        new=AsyncMock(return_value=run),
    ):
        ctx, total = await build_notebook_context(
            nb,
            {
                "sources": {},
                "notes": {},
                "experiments": {"r1": "full content", "r2": "not in context"},
            },
        )
    assert "experiments" in ctx
    assert len(ctx["experiments"]) == 1
    assert ctx["experiments"][0]["id"] == "experiment_run:r1"
    assert "Ablation 1" in total


class TestExperimentsApi:
    def test_export_experiments_endpoint(self, client):
        run = ExperimentRun(
            id="experiment_run:1",
            group="experiment_group:1",
            notebook="notebook:1",
            name="Ours",
            metrics={"F1": 91.2},
        )
        with (
            patch(
                "api.routers.experiments.ExperimentRun.get",
                new=AsyncMock(return_value=run),
            ),
            patch(
                "api.routers.experiments.PaperMetadata.get_for_sources",
                new=AsyncMock(return_value={}),
            ),
        ):
            res = client.post(
                "/api/experiments/export",
                json={"run_ids": ["experiment_run:1"], "format": "latex"},
            )
        assert res.status_code == 200
        assert r"\textbf{91.20}" in res.json()["content"]
