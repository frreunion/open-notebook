from __future__ import annotations

import re
import unicodedata
from typing import Any, ClassVar, Dict, List, Optional

from loguru import logger
from pydantic import Field, field_validator
from surrealdb import RecordID

from open_notebook.database.repository import ensure_record_id, repo_query
from open_notebook.domain.base import ObjectModel
from open_notebook.exceptions import DatabaseOperationError

_ARXIV_MODERN_RE = re.compile(
    r"(?:arxiv:\s*|https?://(?:export\.)?arxiv\.org/(?:abs|pdf|html)/)?(\d{4}\.\d{4,5}(?:v\d+)?)(?:\.pdf)?",
    re.IGNORECASE,
)
_ARXIV_LEGACY_RE = re.compile(
    r"(?:arxiv:\s*|https?://(?:export\.)?arxiv\.org/(?:abs|pdf|html)/)?([a-z-]+(?:\.[a-z-]+)?/\d{7}(?:v\d+)?)(?:\.pdf)?",
    re.IGNORECASE,
)
_DOI_RE = re.compile(
    r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/[^\s\"'<>\]\},;]+)",
    re.IGNORECASE,
)
_CODE_URL_RE = re.compile(
    r"https?://(?:github\.com|huggingface\.co|gitlab\.com)/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*",
    re.IGNORECASE,
)
_SOURCE_CITE_RE = re.compile(r"\[(?:source:)+([A-Za-z0-9_]+)\]")
_ADJACENT_CITE_RE = re.compile(r"\\cite\{([^}]+)\}(?:\s*[,;]?\s*)\\cite\{([^}]+)\}")

_SKIP_TITLE_WORDS = {
    "a",
    "an",
    "the",
    "on",
    "of",
    "in",
    "for",
    "to",
    "with",
    "and",
    "by",
    "from",
    "via",
    "toward",
    "towards",
}


def parse_arxiv_id(raw: str) -> Optional[str]:
    """Parse an arXiv identifier from an ID, prefixed string, or URL."""
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    match = _ARXIV_MODERN_RE.search(text)
    if match:
        return match.group(1)
    match = _ARXIV_LEGACY_RE.search(text)
    if match:
        return match.group(1)
    return None


def parse_doi(raw: str) -> Optional[str]:
    """Parse a DOI from a raw DOI string or doi.org URL."""
    if not raw or not raw.strip():
        return None
    match = _DOI_RE.search(raw.strip())
    if not match:
        return None
    return match.group(1).rstrip(".)")


def extract_code_urls(text: str) -> List[str]:
    """Extract deduplicated repository/model URLs from paper text."""
    if not text:
        return []
    seen: set[str] = set()
    urls: List[str] = []
    for match in _CODE_URL_RE.findall(text):
        cleaned = match.rstrip(".,;:)]}'\"")
        if cleaned.lower().endswith(".git"):
            cleaned = cleaned[:-4]
        key = cleaned.lower()
        if key not in seen:
            seen.add(key)
            urls.append(cleaned)
    return urls


def _ascii_slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", ascii_only.lower())


def generate_bib_key(authors: List[str], year: Optional[int], title: str) -> str:
    """Generate a clean ASCII BibTeX citation key (lastnameYearFirstword)."""
    last_name = "paper"
    if authors:
        first_author = authors[0].strip()
        if "," in first_author:
            candidate = first_author.split(",", 1)[0].strip()
        else:
            parts = first_author.split()
            candidate = parts[-1] if parts else first_author
        slug = _ascii_slug(candidate)
        if slug:
            last_name = slug

    year_part = str(year) if year else "nd"

    words = re.findall(r"[A-Za-z0-9]+", title or "")
    first_word = "work"
    for word in words:
        if word.lower() not in _SKIP_TITLE_WORDS:
            slug = _ascii_slug(word)
            if slug:
                first_word = slug
                break

    return f"{last_name}{year_part}{first_word}"


def _escape_bibtex_value(value: str) -> str:
    return " ".join(str(value).split())


def build_bibtex(
    bib_key: str,
    title: str,
    authors: List[str],
    year: Optional[int] = None,
    venue: Optional[str] = None,
    arxiv_id: Optional[str] = None,
    doi: Optional[str] = None,
    url: Optional[str] = None,
    entry_type: Optional[str] = None,
) -> str:
    """Build a standard BibTeX entry string."""
    clean_key = re.sub(r"[^A-Za-z0-9_:\-]", "", bib_key) or "paper"
    if entry_type:
        kind = entry_type.lower()
    elif venue and any(
        token in venue.lower()
        for token in (
            "conf",
            "proc",
            "neurips",
            "icml",
            "iclr",
            "cvpr",
            "iccv",
            "eccv",
            "acl",
            "emnlp",
            "aaai",
            "ijcai",
            "kdd",
            "sigir",
            "naacl",
        )
    ):
        kind = "inproceedings"
    elif venue and "arxiv" not in venue.lower():
        kind = "article"
    else:
        kind = "misc"

    fields: List[tuple[str, str]] = [("title", f"{{{_escape_bibtex_value(title)}}}")]
    if authors:
        joined_authors = " and ".join(
            _escape_bibtex_value(a) for a in authors if a.strip()
        )
        if joined_authors:
            fields.append(("author", f"{{{joined_authors}}}"))
    if year:
        fields.append(("year", f"{{{year}}}"))
    if venue:
        venue_field = "booktitle" if kind == "inproceedings" else "journal"
        if kind != "misc":
            fields.append((venue_field, f"{{{_escape_bibtex_value(venue)}}}"))
        else:
            fields.append(("howpublished", f"{{{_escape_bibtex_value(venue)}}}"))
    if arxiv_id:
        fields.append(("eprint", f"{{{_escape_bibtex_value(arxiv_id)}}}"))
        fields.append(("archivePrefix", "{arXiv}"))
    if doi:
        fields.append(("doi", f"{{{_escape_bibtex_value(doi)}}}"))
    if url:
        fields.append(("url", f"{{{_escape_bibtex_value(url)}}}"))

    body = ",\n".join(f"  {k} = {v}" for k, v in fields)
    return f"@{kind}{{{clean_key},\n{body}\n}}"


def _parse_bibtex_fields(body: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    i = 0
    n = len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break
        key_start = i
        while i < n and (body[i].isalnum() or body[i] in "_-"):
            i += 1
        key = body[key_start:i].strip().lower()
        while i < n and body[i] in " \t\r\n":
            i += 1
        if not key or i >= n or body[i] != "=":
            while i < n and body[i] != ",":
                i += 1
            continue
        i += 1  # skip '='
        while i < n and body[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        if body[i] == "{":
            depth = 1
            i += 1
            val_start = i
            while i < n and depth > 0:
                if body[i] == "{" and (i == 0 or body[i - 1] != "\\"):
                    depth += 1
                elif body[i] == "}" and (i == 0 or body[i - 1] != "\\"):
                    depth -= 1
                i += 1
            value = body[val_start : i - 1] if depth == 0 else body[val_start:i]
        elif body[i] == '"':
            i += 1
            val_start = i
            while i < n:
                if body[i] == '"' and body[i - 1] != "\\":
                    break
                i += 1
            value = body[val_start:i]
            i += 1
        else:
            val_start = i
            while i < n and body[i] not in ",\r\n":
                i += 1
            value = body[val_start:i]
        fields[key] = " ".join(value.replace("{", "").replace("}", "").split())
    return fields


def parse_bibtex_entries(raw: str) -> List[Dict[str, Any]]:
    """Parse one or more BibTeX entries into structured metadata dicts."""
    entries: List[Dict[str, Any]] = []
    if not raw or not raw.strip():
        return entries

    i = 0
    n = len(raw)
    while i < n:
        at_idx = raw.find("@", i)
        if at_idx == -1:
            break
        brace_idx = raw.find("{", at_idx)
        if brace_idx == -1:
            break
        entry_type = raw[at_idx + 1 : brace_idx].strip().lower()
        if (
            not entry_type
            or not entry_type.isalpha()
            or entry_type in {"comment", "preamble", "string"}
        ):
            i = brace_idx + 1
            continue

        depth = 1
        j = brace_idx + 1
        while j < n and depth > 0:
            if raw[j] == "{":
                depth += 1
            elif raw[j] == "}":
                depth -= 1
            j += 1
        if depth != 0:
            break

        inner = raw[brace_idx + 1 : j - 1]
        full_entry = raw[at_idx:j].strip()
        i = j

        comma_idx = inner.find(",")
        if comma_idx == -1:
            continue
        bib_key = inner[:comma_idx].strip()
        fields = _parse_bibtex_fields(inner[comma_idx + 1 :])

        title = fields.get("title", "").strip() or bib_key
        raw_authors = fields.get("author", "")
        authors = [a.strip() for a in re.split(r"\s+and\s+", raw_authors) if a.strip()]
        year_val: Optional[int] = None
        if fields.get("year"):
            year_match = re.search(r"\b(19|20)\d{2}\b", fields["year"])
            if year_match:
                year_val = int(year_match.group(0))
        venue = (
            fields.get("booktitle")
            or fields.get("journal")
            or fields.get("howpublished")
            or None
        )
        arxiv_id = parse_arxiv_id(fields.get("eprint", "")) or parse_arxiv_id(
            fields.get("url", "")
        )
        doi = parse_doi(fields.get("doi", ""))
        abstract = fields.get("abstract") or None
        url = fields.get("url") or None

        entries.append(
            {
                "entry_type": entry_type,
                "bib_key": bib_key or generate_bib_key(authors, year_val, title),
                "title": title,
                "authors": authors,
                "year": year_val,
                "venue": venue,
                "arxiv_id": arxiv_id,
                "doi": doi,
                "abstract": abstract,
                "url": url,
                "bibtex": full_entry,
            }
        )
    return entries


def replace_source_citations_with_latex(
    text: str, source_to_bib_key: Dict[str, str]
) -> str:
    """Replace Open Notebook [source:id] markers with LaTeX \\cite{bib_key}."""
    if not text or not source_to_bib_key:
        return text

    normalized_map: Dict[str, str] = {}
    for key, bib_key in source_to_bib_key.items():
        if not bib_key:
            continue
        normalized_map[key] = bib_key
        if key.startswith("source:"):
            normalized_map[key.split(":", 1)[1]] = bib_key
        else:
            normalized_map[f"source:{key}"] = bib_key

    def _replace(match: re.Match[str]) -> str:
        raw_id = match.group(1)
        bib_key = normalized_map.get(f"source:{raw_id}") or normalized_map.get(raw_id)
        if bib_key:
            return f"\\cite{{{bib_key}}}"
        return match.group(0)

    result = _SOURCE_CITE_RE.sub(_replace, text)

    # Collapse adjacent \cite{a}\cite{b} into \cite{a,b}
    prev = None
    while prev != result:
        prev = result

        def _merge(match: re.Match[str]) -> str:
            keys_a = [k.strip() for k in match.group(1).split(",") if k.strip()]
            keys_b = [k.strip() for k in match.group(2).split(",") if k.strip()]
            merged: List[str] = []
            for k in keys_a + keys_b:
                if k not in merged:
                    merged.append(k)
            return f"\\cite{{{','.join(merged)}}}"

        result = _ADJACENT_CITE_RE.sub(_merge, result)

    return result


class PaperMetadata(ObjectModel):
    table_name: ClassVar[str] = "paper_metadata"
    nullable_fields: ClassVar[set[str]] = {
        "arxiv_id",
        "doi",
        "year",
        "venue",
        "abstract",
    }

    source: str
    arxiv_id: Optional[str] = None
    doi: Optional[str] = None
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    venue: Optional[str] = None
    abstract: Optional[str] = None
    bib_key: str
    bibtex: str
    code_urls: List[str] = Field(default_factory=list)
    paper_tags: List[str] = Field(default_factory=list)

    @field_validator("id", "source", mode="before")
    @classmethod
    def coerce_record_id(cls, value: Any) -> Any:
        if isinstance(value, RecordID):
            return str(value)
        return value

    def _prepare_save_data(self) -> Dict[str, Any]:
        data = super()._prepare_save_data()
        if data.get("source"):
            data["source"] = ensure_record_id(str(data["source"]))
        return data

    @classmethod
    async def get_by_source(cls, source_id: str) -> Optional["PaperMetadata"]:
        try:
            rows = await repo_query(
                "SELECT * FROM paper_metadata WHERE source = $source LIMIT 1",
                {"source": ensure_record_id(source_id)},
            )
            return cls(**rows[0]) if rows else None
        except Exception as e:
            logger.error(f"Error fetching paper metadata for {source_id}: {e}")
            raise DatabaseOperationError(f"Failed to fetch paper metadata: {e}") from e

    @classmethod
    async def get_for_sources(cls, source_ids: List[str]) -> Dict[str, "PaperMetadata"]:
        unique_ids = sorted({str(sid) for sid in source_ids if sid})
        if not unique_ids:
            return {}
        try:
            rows = await repo_query(
                "SELECT * FROM paper_metadata WHERE source IN $source_ids",
                {"source_ids": [ensure_record_id(sid) for sid in unique_ids]},
            )
            return {str(row["source"]): cls(**row) for row in rows if row.get("source")}
        except Exception as e:
            logger.error(f"Error batch-fetching paper metadata: {e}")
            raise DatabaseOperationError(f"Failed to fetch paper metadata: {e}") from e

    @classmethod
    async def get_for_notebook(cls, notebook_id: str) -> List["PaperMetadata"]:
        try:
            rows = await repo_query(
                """
                SELECT * FROM paper_metadata
                WHERE source IN (SELECT VALUE in FROM reference WHERE out = $notebook_id)
                ORDER BY year DESC, bib_key ASC
                """,
                {"notebook_id": ensure_record_id(notebook_id)},
            )
            return [cls(**row) for row in rows]
        except Exception as e:
            logger.error(
                f"Error fetching paper metadata for notebook {notebook_id}: {e}"
            )
            raise DatabaseOperationError(f"Failed to fetch paper metadata: {e}") from e
