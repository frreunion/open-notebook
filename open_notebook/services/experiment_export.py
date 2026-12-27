from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List, Literal, Optional

from open_notebook.domain.experiment import (
    VALID_RUN_STATUSES,
    VALID_RUN_TYPES,
    ExperimentGroup,
    ExperimentRun,
)

_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

_META_KEYS = {
    "name",
    "run_name",
    "model_name",
    "model",
    "dataset",
    "seed",
    "hardware",
    "gpu",
    "repo_url",
    "git_commit",
    "commit",
    "run_command",
    "status",
    "state",
    "run_type",
    "hypothesis",
    "notes",
    "is_paper_reported",
}
_HYPERPARAM_KEYS = {
    "lr",
    "learning_rate",
    "batch_size",
    "epochs",
    "epoch",
    "steps",
    "max_steps",
    "optimizer",
    "scheduler",
    "precision",
    "lora_r",
    "lora_alpha",
    "weight_decay",
    "warmup_steps",
    "warmup_ratio",
    "dropout",
    "grad_accum",
}
_COMPUTE_KEYS = {
    "gpu_hours",
    "params_m",
    "flops_g",
    "peak_vram_gb",
    "infer_latency_ms",
}


def escape_latex(text: str) -> str:
    """Escape LaTeX special characters in plain text."""
    return "".join(_LATEX_ESCAPES.get(ch, ch) for ch in str(text))


def _to_numeric(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _resolve_metric_meta(
    group: Optional[ExperimentGroup], metric_name: str
) -> tuple[bool, int]:
    if group and group.primary_metrics:
        for item in group.primary_metrics:
            if isinstance(item, dict) and item.get("name") == metric_name:
                higher = bool(item.get("higher_is_better", True))
                decimals = int(item.get("decimals", 2))
                return higher, max(0, min(6, decimals))
    lower_hints = (
        "loss",
        "err",
        "error",
        "perplexity",
        "ppl",
        "latency",
        "wer",
        "cer",
        "mae",
        "mse",
        "rmse",
        "fid",
    )
    higher = not any(hint in metric_name.lower() for hint in lower_hints)
    return higher, 2


def _collect_metric_columns(
    runs: List[ExperimentRun],
    group: Optional[ExperimentGroup],
    metric_columns: Optional[List[str]],
) -> List[str]:
    if metric_columns:
        return list(metric_columns)
    cols: List[str] = []
    if group and group.primary_metrics:
        for item in group.primary_metrics:
            if isinstance(item, dict) and item.get("name"):
                name = str(item["name"])
                if name not in cols:
                    cols.append(name)
    for run in runs:
        for k in (run.metrics or {}).keys():
            if k not in cols:
                cols.append(k)
        for k in (run.reported_metrics or {}).keys():
            if k not in cols:
                cols.append(k)
    return cols


def _collect_ablation_columns(
    runs: List[ExperimentRun], group: Optional[ExperimentGroup]
) -> List[str]:
    cols: List[str] = []
    if group and group.ablation_factors:
        for factor in group.ablation_factors:
            if factor and factor not in cols:
                cols.append(factor)
    for run in runs:
        for k in (run.ablation_flags or {}).keys():
            if k not in cols:
                cols.append(k)
    return cols


def _collect_compute_columns(runs: List[ExperimentRun]) -> List[str]:
    cols: List[str] = []
    for run in runs:
        for k in (run.compute_cost or {}).keys():
            if k not in cols:
                cols.append(k)
    return cols


def _display_metric_value(run: ExperimentRun, col: str) -> Any:
    if run.metrics and col in run.metrics and run.metrics[col] is not None:
        return run.metrics[col]
    if run.is_paper_reported and run.reported_metrics and col in run.reported_metrics:
        return run.reported_metrics[col]
    return None


def _rank_column_values(
    runs: List[ExperimentRun], col: str, higher_is_better: bool
) -> tuple[Optional[float], Optional[float]]:
    numeric_values = sorted(
        {
            val
            for run in runs
            if (val := _to_numeric(_display_metric_value(run, col))) is not None
        },
        reverse=higher_is_better,
    )
    if not numeric_values:
        return None, None
    best = numeric_values[0]
    second = numeric_values[1] if len(numeric_values) > 1 else None
    return best, second


def _run_citation_suffix(
    run: ExperimentRun, source_bib_keys: Optional[Dict[str, str]]
) -> str:
    if not source_bib_keys or not run.source_refs:
        return ""
    keys: List[str] = []
    for ref in run.source_refs:
        bib_key = source_bib_keys.get(ref) or source_bib_keys.get(ref.split(":", 1)[-1])
        if bib_key and bib_key not in keys:
            keys.append(bib_key)
    return f"~\\cite{{{','.join(keys)}}}" if keys else ""


def generate_latex_table(
    runs: List[ExperimentRun],
    group: Optional[ExperimentGroup] = None,
    metric_columns: Optional[List[str]] = None,
    include_ablation: bool = True,
    include_compute: bool = False,
    highlight_best: bool = True,
    two_column: bool = False,
    caption: Optional[str] = None,
    label: Optional[str] = None,
    source_bib_keys: Optional[Dict[str, str]] = None,
) -> str:
    """Generate a booktabs LaTeX table comparing experiment runs."""
    metrics = _collect_metric_columns(runs, group, metric_columns)
    ablations = _collect_ablation_columns(runs, group) if include_ablation else []
    computes = _collect_compute_columns(runs) if include_compute else []

    col_spec = (
        "l" + ("c" * len(ablations)) + ("c" * len(computes)) + ("c" * len(metrics))
    )
    env = "table*" if two_column else "table"

    metric_meta = {m: _resolve_metric_meta(group, m) for m in metrics}
    best_second = {m: _rank_column_values(runs, m, metric_meta[m][0]) for m in metrics}

    header_cells = ["Method"]
    header_cells.extend(escape_latex(a) for a in ablations)
    header_cells.extend(escape_latex(c) for c in computes)
    for m in metrics:
        higher, _ = metric_meta[m]
        arrow = " $\\uparrow$" if higher else " $\\downarrow$"
        header_cells.append(f"{escape_latex(m)}{arrow}")

    body_lines: List[str] = []
    for run in runs:
        cite = _run_citation_suffix(run, source_bib_keys)
        name_cell = f"{escape_latex(run.name)}{cite}"
        row = [name_cell]

        for a in ablations:
            flag = (run.ablation_flags or {}).get(a)
            row.append("\\checkmark" if flag else "--")

        for c in computes:
            val = (run.compute_cost or {}).get(c)
            row.append(escape_latex(val) if val is not None else "--")

        for m in metrics:
            raw_val = _display_metric_value(run, m)
            num_val = _to_numeric(raw_val)
            _, decimals = metric_meta[m]
            if raw_val is None:
                row.append("--")
                continue
            formatted = (
                f"{num_val:.{decimals}f}"
                if num_val is not None
                else escape_latex(raw_val)
            )
            if highlight_best and num_val is not None:
                best, second = best_second[m]
                if best is not None and abs(num_val - best) < 1e-9:
                    formatted = f"\\textbf{{{formatted}}}"
                elif second is not None and abs(num_val - second) < 1e-9:
                    formatted = f"\\underline{{{formatted}}}"
            row.append(formatted)

        body_lines.append(" & ".join(row) + " \\\\")

    caption_text = escape_latex(
        caption or (group.name if group else "Experiment Results")
    )
    label_text = label or "tab:experiment-results"

    lines = [
        f"\\begin{{{env}}}[t]",
        "\\centering",
        f"\\caption{{{caption_text}}}",
        f"\\label{{{label_text}}}",
        f"\\begin{{tabular}}{{{col_spec}}}",
        "\\toprule",
        " & ".join(header_cells) + " \\\\",
        "\\midrule",
        *body_lines,
        "\\bottomrule",
        "\\end{tabular}",
        f"\\end{{{env}}}",
    ]
    return "\n".join(lines)


def generate_markdown_table(
    runs: List[ExperimentRun],
    group: Optional[ExperimentGroup] = None,
    metric_columns: Optional[List[str]] = None,
    include_ablation: bool = True,
    include_compute: bool = False,
) -> str:
    """Generate a GitHub-flavored Markdown comparison table for runs."""
    metrics = _collect_metric_columns(runs, group, metric_columns)
    ablations = _collect_ablation_columns(runs, group) if include_ablation else []
    computes = _collect_compute_columns(runs) if include_compute else []

    headers = [
        "Run",
        "Type",
        "Status",
        "Model",
        "Dataset",
        *ablations,
        *computes,
        *metrics,
    ]
    sep = ["---"] * len(headers)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for run in runs:
        row = [
            run.name.replace("|", "/"),
            run.run_type,
            run.status,
            (run.model_name or "--").replace("|", "/"),
            (run.dataset or "--").replace("|", "/"),
        ]
        for a in ablations:
            row.append("✓" if (run.ablation_flags or {}).get(a) else "—")
        for c in computes:
            val = (run.compute_cost or {}).get(c)
            row.append(str(val) if val is not None else "--")
        for m in metrics:
            val = _display_metric_value(run, m)
            num_val = _to_numeric(val)
            _, decimals = _resolve_metric_meta(group, m)
            if val is None:
                row.append("--")
            elif num_val is not None:
                row.append(f"{num_val:.{decimals}f}")
            else:
                row.append(str(val))
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def generate_csv_export(
    runs: List[ExperimentRun],
    group: Optional[ExperimentGroup] = None,
    metric_columns: Optional[List[str]] = None,
    include_ablation: bool = True,
    include_compute: bool = False,
) -> str:
    """Generate CSV export of experiment runs."""
    metrics = _collect_metric_columns(runs, group, metric_columns)
    ablations = _collect_ablation_columns(runs, group) if include_ablation else []
    computes = _collect_compute_columns(runs) if include_compute else []

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "name",
            "run_type",
            "status",
            "is_paper_reported",
            "model_name",
            "dataset",
            "seed",
            "hardware",
            "git_commit",
            *[f"ablation:{a}" for a in ablations],
            *[f"compute:{c}" for c in computes],
            *metrics,
            "hypothesis",
            "notes",
        ]
    )
    for run in runs:
        writer.writerow(
            [
                run.name,
                run.run_type,
                run.status,
                run.is_paper_reported,
                run.model_name or "",
                run.dataset or "",
                run.seed if run.seed is not None else "",
                run.hardware or "",
                run.git_commit or "",
                *[bool((run.ablation_flags or {}).get(a)) for a in ablations],
                *[(run.compute_cost or {}).get(c, "") for c in computes],
                *[
                    ""
                    if _display_metric_value(run, m) is None
                    else _display_metric_value(run, m)
                    for m in metrics
                ],
                run.hypothesis or "",
                run.notes or "",
            ]
        )
    return buf.getvalue()


def _coerce_scalar(raw: Any) -> Any:
    if isinstance(raw, (int, float, bool)) or raw is None:
        return raw
    text = str(raw).strip()
    if text == "":
        return None
    if text.lower() in {"true", "false"}:
        return text.lower() == "true"
    try:
        if "." in text or "e" in text.lower():
            return float(text)
        return int(text)
    except ValueError:
        return text


def _normalize_row_to_run_payload(row: Dict[str, Any], index: int) -> Dict[str, Any]:
    hyperparams: Dict[str, Any] = {}
    metrics: Dict[str, Any] = {}
    compute_cost: Dict[str, Any] = {}
    ablation_flags: Dict[str, bool] = {}

    if isinstance(row.get("hyperparams"), dict):
        hyperparams.update(row["hyperparams"])
    if isinstance(row.get("metrics"), dict):
        metrics.update(row["metrics"])
    if isinstance(row.get("compute_cost"), dict):
        compute_cost.update(row["compute_cost"])
    if isinstance(row.get("ablation_flags"), dict):
        ablation_flags.update({k: bool(v) for k, v in row["ablation_flags"].items()})

    name = str(
        row.get("name")
        or row.get("run_name")
        or row.get("Name")
        or f"Imported Run {index + 1}"
    ).strip()
    model_name = row.get("model_name") or row.get("model")
    dataset = row.get("dataset")
    hardware = row.get("hardware") or row.get("gpu")
    git_commit = row.get("git_commit") or row.get("commit")
    repo_url = row.get("repo_url")
    run_command = row.get("run_command")
    hypothesis = row.get("hypothesis")
    notes = row.get("notes")

    raw_status = (
        str(row.get("status") or row.get("state") or "completed").strip().lower()
    )
    if raw_status == "finished":
        raw_status = "completed"
    status = raw_status if raw_status in VALID_RUN_STATUSES else "completed"

    raw_type = str(row.get("run_type") or "proposed").strip().lower()
    run_type = raw_type if raw_type in VALID_RUN_TYPES else "proposed"

    seed_raw = _coerce_scalar(row.get("seed"))
    seed = (
        int(seed_raw)
        if isinstance(seed_raw, (int, float)) and not isinstance(seed_raw, bool)
        else None
    )

    for key, val in row.items():
        if key in {
            "hyperparams",
            "metrics",
            "compute_cost",
            "ablation_flags",
            "reported_metrics",
            "artifacts",
            "source_refs",
            "Name",
        }:
            continue
        lower_k = key.strip().lower()
        if lower_k in _META_KEYS:
            continue
        if lower_k.startswith("ablation:"):
            ablation_flags[key.split(":", 1)[1]] = bool(_coerce_scalar(val))
            continue
        if lower_k.startswith("compute:"):
            coerced = _coerce_scalar(val)
            if coerced is not None:
                compute_cost[key.split(":", 1)[1]] = coerced
            continue
        coerced = _coerce_scalar(val)
        if coerced is None:
            continue
        if lower_k in _HYPERPARAM_KEYS:
            hyperparams[key] = coerced
        elif lower_k in _COMPUTE_KEYS:
            compute_cost[key] = coerced
        elif isinstance(coerced, (int, float)) and not isinstance(coerced, bool):
            metrics[key] = coerced
        else:
            hyperparams[key] = coerced

    return {
        "name": name,
        "run_type": run_type,
        "status": status,
        "is_paper_reported": bool(row.get("is_paper_reported", False)),
        "model_name": str(model_name).strip() if model_name else None,
        "dataset": str(dataset).strip() if dataset else None,
        "seed": seed,
        "hardware": str(hardware).strip() if hardware else None,
        "repo_url": str(repo_url).strip() if repo_url else None,
        "git_commit": str(git_commit).strip() if git_commit else None,
        "run_command": str(run_command).strip() if run_command else None,
        "hypothesis": str(hypothesis).strip() if hypothesis else None,
        "notes": str(notes).strip() if notes else None,
        "hyperparams": hyperparams,
        "metrics": metrics,
        "reported_metrics": row.get("reported_metrics")
        if isinstance(row.get("reported_metrics"), dict)
        else {},
        "compute_cost": compute_cost,
        "ablation_flags": ablation_flags,
    }


def parse_runs_csv_or_json(
    content: str, fmt: Literal["csv", "json"]
) -> List[Dict[str, Any]]:
    """Parse W&B, MLflow, TensorBoard, or generic CSV/JSON into run dicts."""
    if not content or not content.strip():
        return []
    if fmt == "json":
        parsed = json.loads(content)
        rows = parsed if isinstance(parsed, list) else [parsed]
        return [
            _normalize_row_to_run_payload(row, idx)
            for idx, row in enumerate(rows)
            if isinstance(row, dict)
        ]

    reader = csv.DictReader(io.StringIO(content.strip()))
    return [
        _normalize_row_to_run_payload(dict(row), idx)
        for idx, row in enumerate(reader)
        if row
    ]


def generate_python_ingest_snippet(
    api_base_url: str, group_id: str, notebook_id: str
) -> str:
    """Generate a stdlib-only Python snippet for logging DL runs after training."""
    endpoint = f"{api_base_url.rstrip('/')}/api/experiments/runs/ingest"
    return f'''import json, os, subprocess, urllib.request

def log_experiment_run(name, metrics, hyperparams=None, model_name=None, dataset=None, seed=None, notes=""):
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        commit = None
    payload = {{
        "group_id": "{group_id}",
        "notebook_id": "{notebook_id}",
        "name": name,
        "run_type": "proposed",
        "status": "completed",
        "model_name": model_name,
        "dataset": dataset,
        "seed": seed,
        "git_commit": commit,
        "hyperparams": hyperparams or {{}},
        "metrics": metrics,
        "notes": notes,
    }}
    headers = {{"Content-Type": "application/json"}}
    password = os.getenv("OPEN_NOTEBOOK_PASSWORD")
    if password:
        headers["Authorization"] = f"Bearer {{password}}"
    req = urllib.request.Request(
        "{endpoint}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))
'''
