from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from ai_prompter import Prompter
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from open_notebook.ai.provision import provision_langchain_model
from open_notebook.domain.experiment import ExperimentGroup, ExperimentRun
from open_notebook.domain.notebook import Source
from open_notebook.domain.paper_meta import extract_code_urls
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


class ExtractedBaseline(BaseModel):
    model_name: Optional[str] = None
    dataset: Optional[str] = None
    hyperparams: Dict[str, Any] = Field(default_factory=dict)
    hardware: Optional[str] = None
    compute_cost: Dict[str, Any] = Field(default_factory=dict)
    reported_metrics: Dict[str, Any] = Field(default_factory=dict)
    code_urls: List[str] = Field(default_factory=list)
    notes: Optional[str] = None
    evidence_quotes: List[str] = Field(default_factory=list)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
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


async def extract_baseline_from_source(
    source: Source, model_id: Optional[str] = None
) -> ExtractedBaseline:
    """Extract DL reproduction hyperparameters and reported metrics from a paper Source."""
    content = (source.full_text or "").strip()
    if not content:
        raise InvalidInputError("Source has no extracted text to analyze")

    truncated_content = content[:60000]
    prompt_text = Prompter(prompt_template="experiments/extract_baseline").render(
        data={"title": source.title or "Untitled paper", "content": truncated_content}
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
            raise IncompleteGenerationError("Model returned an empty extraction result")
        parsed = _extract_json_object(raw)
        baseline = ExtractedBaseline.model_validate(parsed)
        regex_urls = extract_code_urls(content)
        baseline.code_urls = list(dict.fromkeys([*baseline.code_urls, *regex_urls]))
        return baseline
    except OpenNotebookError:
        raise
    except Exception as e:
        exc_class, message = classify_error(e)
        raise exc_class(message) from e


async def draft_experiment_analysis(
    runs: List[ExperimentRun],
    group: Optional[ExperimentGroup],
    section_type: str = "main_results",
    language: str = "en",
    source_bib_keys: Optional[Dict[str, str]] = None,
    model_id: Optional[str] = None,
) -> str:
    """Draft a grounded academic paper section from selected experiment runs."""
    if not runs:
        raise InvalidInputError("Select at least one experiment run to draft analysis")

    bib_map = source_bib_keys or {}
    runs_payload = []
    for run in runs:
        item = run.get_context(context_size="long")
        bib_keys = [bib_map[ref] for ref in (run.source_refs or []) if ref in bib_map]
        if bib_keys:
            item["bib_keys"] = bib_keys
        runs_payload.append(item)

    language_label = "Chinese (Simplified)" if language.startswith("zh") else "English"
    section_labels = {
        "setup": "Experimental Setup",
        "main_results": "Main Results",
        "ablation": "Ablation Study",
    }
    prompt_text = Prompter(prompt_template="experiments/draft_analysis").render(
        data={
            "group_name": group.name if group else "Selected Experiments",
            "section_type": section_labels.get(section_type, section_type),
            "language_label": language_label,
            "runs_json": json.dumps(runs_payload, ensure_ascii=False, indent=2),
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
            raise IncompleteGenerationError("Model returned an empty draft")
        return draft.strip()
    except OpenNotebookError:
        raise
    except Exception as e:
        exc_class, message = classify_error(e)
        raise exc_class(message) from e
