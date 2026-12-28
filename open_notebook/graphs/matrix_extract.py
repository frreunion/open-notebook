from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from ai_prompter import Prompter
from langchain_core.messages import HumanMessage

from open_notebook.ai.provision import provision_langchain_model
from open_notebook.domain.matrix import LiteratureMatrix, MatrixCell, MatrixColumn
from open_notebook.domain.notebook import Source
from open_notebook.exceptions import (
    IncompleteGenerationError,
    InvalidInputError,
    OpenNotebookError,
)
from open_notebook.utils import clean_thinking_content
from open_notebook.utils.error_classifier import classify_error
from open_notebook.utils.text_utils import extract_text_content

_JSON_BLOCK_RE = re.compile(
    r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE
)


def _parse_json_object(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    block_match = _JSON_BLOCK_RE.search(cleaned)
    candidate = block_match.group(1) if block_match else cleaned
    if not block_match:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            candidate = cleaned[start : end + 1]
    data = json.loads(candidate)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from model output")
    return data


async def extract_matrix_row(
    source: Source,
    columns: List[MatrixColumn],
    model_id: Optional[str] = None,
) -> Dict[str, Dict[str, str]]:
    """Extract all requested matrix columns for one paper in a single LLM call."""
    content = (source.full_text or "").strip()
    if not content:
        raise InvalidInputError(f"Source {source.id} has no extracted text")
    if not columns:
        return {}

    columns_spec = json.dumps(
        [
            {"key": c.key, "label": c.label, "instruction": c.prompt_instruction}
            for c in columns
        ],
        ensure_ascii=False,
        indent=2,
    )
    prompt_text = Prompter(prompt_template="matrix/extract_row").render(
        data={
            "title": source.title or "Untitled paper",
            "columns_spec": columns_spec,
            "content": content[:60000],
        }
    )

    try:
        model = await provision_langchain_model(
            prompt_text,
            model_id,
            "transformation",
            max_tokens=4096,
        )
        response = await model.ainvoke([HumanMessage(content=prompt_text)])
        raw = clean_thinking_content(extract_text_content(response.content))
        if not raw.strip():
            raise IncompleteGenerationError("Model returned an empty matrix extraction")
        parsed = _parse_json_object(raw)

        result: Dict[str, Dict[str, str]] = {}
        for col in columns:
            entry = parsed.get(col.key)
            if isinstance(entry, dict):
                result[col.key] = {
                    "value": str(entry.get("value") or "Not stated").strip(),
                    "evidence": str(entry.get("evidence") or "").strip(),
                }
            elif entry is not None:
                result[col.key] = {
                    "value": str(entry).strip(),
                    "evidence": "",
                }
            else:
                result[col.key] = {"value": "Not stated", "evidence": ""}
        return result
    except OpenNotebookError:
        raise
    except Exception as e:
        exc_class, message = classify_error(e)
        raise exc_class(message) from e


async def draft_related_work(
    matrix: LiteratureMatrix,
    cells_by_source: Dict[str, List[MatrixCell]],
    sources_meta: Dict[str, Dict[str, Any]],
    research_topic: str,
    key_differences: str,
    language: str = "en",
    model_id: Optional[str] = None,
) -> str:
    """Draft a thematically organized Related Work section from matrix cells."""
    if not cells_by_source and not sources_meta:
        raise InvalidInputError("No papers available to generate Related Work")

    papers_payload: List[Dict[str, Any]] = []
    source_ids = list(dict.fromkeys([*sources_meta.keys(), *cells_by_source.keys()]))
    for sid in source_ids:
        meta = sources_meta.get(sid, {})
        cell_map = {
            c.column_key: c.value for c in cells_by_source.get(sid, []) if c.value
        }
        papers_payload.append(
            {
                "source_id": sid,
                "title": meta.get("title") or sid,
                "year": meta.get("year"),
                "bib_key": meta.get("bib_key"),
                "fields": cell_map,
            }
        )

    language_label = "Chinese (Simplified)" if language.startswith("zh") else "English"
    prompt_text = Prompter(prompt_template="matrix/draft_related_work").render(
        data={
            "matrix_name": matrix.name,
            "research_topic": research_topic.strip(),
            "key_differences": key_differences.strip(),
            "language_label": language_label,
            "papers_json": json.dumps(papers_payload, ensure_ascii=False, indent=2),
        }
    )

    try:
        model = await provision_langchain_model(
            prompt_text,
            model_id,
            "transformation",
            max_tokens=4096,
        )
        response = await model.ainvoke([HumanMessage(content=prompt_text)])
        draft = clean_thinking_content(extract_text_content(response.content))
        if not draft.strip():
            raise IncompleteGenerationError(
                "Model returned an empty Related Work draft"
            )
        return draft.strip()
    except OpenNotebookError:
        raise
    except Exception as e:
        exc_class, message = classify_error(e)
        raise exc_class(message) from e
