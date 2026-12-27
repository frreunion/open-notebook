from __future__ import annotations

import csv
import io
from typing import Dict, List, Optional

from open_notebook.domain.matrix import LiteratureMatrix, MatrixCell
from open_notebook.services.experiment_export import escape_latex


def _cell_index(cells: List[MatrixCell]) -> Dict[tuple[str, str], MatrixCell]:
    return {(str(c.source), c.column_key): c for c in cells}


def export_matrix_latex(
    matrix: LiteratureMatrix,
    cells: List[MatrixCell],
    source_titles: Dict[str, str],
    source_bib_keys: Optional[Dict[str, str]] = None,
    column_keys: Optional[List[str]] = None,
    two_column: bool = True,
) -> str:
    """Export a literature matrix as a booktabs LaTeX table with \\cite{} support."""
    cols = [
        c for c in matrix.parsed_columns() if not column_keys or c.key in column_keys
    ]
    index = _cell_index(cells)
    source_ids = list(source_titles.keys()) or sorted({str(c.source) for c in cells})
    bib_map = source_bib_keys or {}

    env = "table*" if two_column else "table"
    col_spec = "l" + ("p{2.8cm}" * len(cols))
    header = " & ".join(["Paper", *(escape_latex(c.label) for c in cols)]) + " \\\\"

    body_lines: List[str] = []
    for sid in source_ids:
        title = escape_latex(source_titles.get(sid, sid))
        bib_key = bib_map.get(sid)
        paper_cell = f"{title}~\\cite{{{bib_key}}}" if bib_key else title
        row = [paper_cell]
        for col in cols:
            cell = index.get((sid, col.key))
            val = " ".join((cell.value if cell else "").split())
            row.append(escape_latex(val) if val else "--")
        body_lines.append(" & ".join(row) + " \\\\")

    return "\n".join(
        [
            f"\\begin{{{env}}}[t]",
            "\\centering",
            "\\small",
            f"\\caption{{{escape_latex(matrix.name)}}}",
            "\\label{tab:literature-matrix}",
            f"\\begin{{tabular}}{{{col_spec}}}",
            "\\toprule",
            header,
            "\\midrule",
            *body_lines,
            "\\bottomrule",
            "\\end{tabular}",
            f"\\end{{{env}}}",
        ]
    )


def export_matrix_markdown(
    matrix: LiteratureMatrix,
    cells: List[MatrixCell],
    source_titles: Dict[str, str],
    column_keys: Optional[List[str]] = None,
) -> str:
    """Export a literature matrix as a Markdown table."""
    cols = [
        c for c in matrix.parsed_columns() if not column_keys or c.key in column_keys
    ]
    index = _cell_index(cells)
    source_ids = list(source_titles.keys()) or sorted({str(c.source) for c in cells})

    headers = ["Paper", *(c.label for c in cols)]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for sid in source_ids:
        title = source_titles.get(sid, sid).replace("|", "/")
        row = [title]
        for col in cols:
            cell = index.get((sid, col.key))
            val = " ".join((cell.value if cell else "").split()).replace("|", "/")
            row.append(val or "--")
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def export_matrix_csv(
    matrix: LiteratureMatrix,
    cells: List[MatrixCell],
    source_titles: Dict[str, str],
    column_keys: Optional[List[str]] = None,
) -> str:
    """Export a literature matrix as CSV."""
    cols = [
        c for c in matrix.parsed_columns() if not column_keys or c.key in column_keys
    ]
    index = _cell_index(cells)
    source_ids = list(source_titles.keys()) or sorted({str(c.source) for c in cells})

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["source_id", "paper", *(c.label for c in cols)])
    for sid in source_ids:
        row = [sid, source_titles.get(sid, sid)]
        for col in cols:
            cell = index.get((sid, col.key))
            row.append(cell.value if cell else "")
        writer.writerow(row)
    return buf.getvalue()
