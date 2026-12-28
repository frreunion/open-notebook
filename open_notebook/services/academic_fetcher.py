from __future__ import annotations

import os
import re
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx
from loguru import logger

from open_notebook.config import UPLOADS_FOLDER
from open_notebook.domain.paper_meta import (
    build_bibtex,
    extract_code_urls,
    generate_bib_key,
    parse_arxiv_id,
    parse_doi,
)
from open_notebook.exceptions import (
    ExternalServiceError,
    InvalidInputError,
    NotFoundError,
)
from open_notebook.utils.url_validation import validate_url

_ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}
_XML_TAG_RE = re.compile(r"<[^>]+>")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _max_download_bytes() -> int:
    try:
        mb = int(os.getenv("OPEN_NOTEBOOK_MAX_UPLOAD_SIZE_MB", "100"))
    except ValueError:
        mb = 100
    return max(1, mb) * 1024 * 1024


def detect_identifiers_from_text(text: str) -> Tuple[Optional[str], Optional[str]]:
    """Inspect the first 4,000 characters of extracted text for an arXiv ID or DOI."""
    head = (text or "")[:4000]
    arxiv_match = re.search(
        r"arXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[a-z-]+)?/\d{7}(?:v\d+)?)",
        head,
        re.IGNORECASE,
    )
    doi_match = re.search(
        r"(?:doi:\s*|https?://(?:dx\.)?doi\.org/|\b)(10\.\d{4,9}/[^\s\"'<>\]\},;]+)",
        head,
        re.IGNORECASE,
    )
    arxiv_id = arxiv_match.group(1) if arxiv_match else None
    doi = doi_match.group(1).rstrip(".)") if doi_match else None
    return arxiv_id, doi


async def fetch_arxiv_metadata(identifier: str) -> Dict[str, Any]:
    """Fetch paper metadata from the arXiv Atom API."""
    arxiv_id = parse_arxiv_id(identifier)
    if not arxiv_id:
        raise InvalidInputError(f"Invalid arXiv ID or URL: {identifier}")

    api_url = f"https://export.arxiv.org/api/query?id_list={arxiv_id}"
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(api_url)
            response.raise_for_status()
            xml_text = response.text
    except httpx.HTTPError as e:
        logger.error(f"arXiv API request failed for {arxiv_id}: {e}")
        raise ExternalServiceError(f"Failed to fetch metadata from arXiv: {e}") from e

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ExternalServiceError(f"Malformed XML response from arXiv: {e}") from e

    entry = root.find("atom:entry", _ATOM_NS)
    if entry is None:
        raise NotFoundError(f"arXiv paper not found: {arxiv_id}")

    title_el = entry.find("atom:title", _ATOM_NS)
    title = (
        " ".join((title_el.text or "").split()) if title_el is not None else arxiv_id
    )
    if not title or title.lower() == "error":
        raise NotFoundError(f"arXiv paper not found: {arxiv_id}")

    summary_el = entry.find("atom:summary", _ATOM_NS)
    abstract = (
        " ".join((summary_el.text or "").split()) if summary_el is not None else ""
    )

    authors: List[str] = []
    for author_el in entry.findall("atom:author", _ATOM_NS):
        name_el = author_el.find("atom:name", _ATOM_NS)
        if name_el is not None and name_el.text:
            authors.append(" ".join(name_el.text.split()))

    published_el = entry.find("atom:published", _ATOM_NS)
    year: Optional[int] = None
    if published_el is not None and published_el.text:
        year_match = re.match(r"(\d{4})", published_el.text.strip())
        if year_match:
            year = int(year_match.group(1))

    doi_el = entry.find("arxiv:doi", _ATOM_NS)
    doi = parse_doi(doi_el.text or "") if doi_el is not None and doi_el.text else None

    comment_el = entry.find("arxiv:comment", _ATOM_NS)
    comment = (
        " ".join((comment_el.text or "").split()) if comment_el is not None else ""
    )
    journal_ref_el = entry.find("arxiv:journal_ref", _ATOM_NS)
    venue = (
        " ".join((journal_ref_el.text or "").split())
        if journal_ref_el is not None and journal_ref_el.text
        else f"arXiv preprint arXiv:{arxiv_id}"
    )

    canonical_id = arxiv_id
    id_el = entry.find("atom:id", _ATOM_NS)
    if id_el is not None and id_el.text:
        parsed = parse_arxiv_id(id_el.text)
        if parsed:
            canonical_id = parsed

    abs_url = f"https://arxiv.org/abs/{canonical_id}"
    pdf_url = f"https://arxiv.org/pdf/{canonical_id}.pdf"
    code_urls = extract_code_urls(f"{abstract}\n{comment}")
    bib_key = generate_bib_key(authors, year, title)
    bibtex = build_bibtex(
        bib_key=bib_key,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        arxiv_id=canonical_id,
        doi=doi,
        url=abs_url,
    )

    return {
        "title": title,
        "authors": authors,
        "year": year,
        "venue": venue,
        "abstract": abstract or None,
        "arxiv_id": canonical_id,
        "doi": doi,
        "url": abs_url,
        "pdf_url": pdf_url,
        "code_urls": code_urls,
        "bib_key": bib_key,
        "bibtex": bibtex,
    }


async def fetch_doi_metadata(identifier: str) -> Dict[str, Any]:
    """Fetch paper metadata from the Crossref Works API."""
    doi = parse_doi(identifier)
    if not doi:
        raise InvalidInputError(f"Invalid DOI or URL: {identifier}")

    api_url = f"https://api.crossref.org/works/{doi}"
    headers = {
        "User-Agent": "OpenNotebookResearch/1.0 (https://github.com/frreunion/open-notebook)"
    }
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(api_url, headers=headers)
            if response.status_code == 404:
                raise NotFoundError(f"DOI not found: {doi}")
            response.raise_for_status()
            payload = response.json()
    except NotFoundError:
        raise
    except httpx.HTTPError as e:
        logger.error(f"Crossref API request failed for {doi}: {e}")
        raise ExternalServiceError(
            f"Failed to fetch metadata from Crossref: {e}"
        ) from e
    except ValueError as e:
        raise ExternalServiceError(f"Invalid JSON response from Crossref: {e}") from e

    msg = payload.get("message") or {}
    titles = msg.get("title") or []
    title = " ".join(str(titles[0]).split()) if titles else doi

    authors: List[str] = []
    for author in msg.get("author") or []:
        if not isinstance(author, dict):
            continue
        given = str(author.get("given") or "").strip()
        family = str(author.get("family") or "").strip()
        full = f"{given} {family}".strip() or str(author.get("name") or "").strip()
        if full:
            authors.append(full)

    year: Optional[int] = None
    for date_field in ("published-print", "published-online", "issued", "created"):
        parts = (msg.get(date_field) or {}).get("date-parts") or []
        if parts and isinstance(parts[0], list) and parts[0]:
            try:
                year = int(parts[0][0])
                break
            except (TypeError, ValueError):
                continue

    venues = msg.get("container-title") or []
    venue = " ".join(str(venues[0]).split()) if venues else None

    raw_abstract = str(msg.get("abstract") or "")
    abstract = (
        " ".join(_XML_TAG_RE.sub(" ", raw_abstract).split()) if raw_abstract else None
    )

    pdf_url: Optional[str] = None
    for link in msg.get("link") or []:
        if isinstance(link, dict) and link.get("content-type") == "application/pdf":
            candidate = str(link.get("URL") or "").strip()
            if candidate.startswith(("http://", "https://")):
                pdf_url = candidate
                break

    url = str(msg.get("URL") or f"https://doi.org/{doi}")
    code_urls = extract_code_urls(abstract or "")
    bib_key = generate_bib_key(authors, year, title)
    bibtex = build_bibtex(
        bib_key=bib_key,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        arxiv_id=None,
        doi=doi,
        url=url,
    )

    return {
        "title": title,
        "authors": authors,
        "year": year,
        "venue": venue,
        "abstract": abstract,
        "arxiv_id": None,
        "doi": doi,
        "url": url,
        "pdf_url": pdf_url,
        "code_urls": code_urls,
        "bib_key": bib_key,
        "bibtex": bibtex,
    }


async def download_pdf_to_uploads(pdf_url: str, filename_hint: str) -> str:
    """Download a remote PDF into UPLOADS_FOLDER after SSRF and PDF checks."""
    try:
        await validate_url(pdf_url, "academic_import")
    except ValueError as e:
        raise InvalidInputError(f"Blocked PDF URL: {e}") from e

    max_bytes = _max_download_bytes()
    try:
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            async with client.stream("GET", pdf_url) as response:
                response.raise_for_status()
                chunks: List[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > max_bytes:
                        raise InvalidInputError(
                            f"PDF exceeds maximum upload size ({max_bytes // (1024 * 1024)} MB)"
                        )
                    chunks.append(chunk)
                content = b"".join(chunks)
    except InvalidInputError:
        raise
    except httpx.HTTPError as e:
        raise ExternalServiceError(f"Failed to download PDF from {pdf_url}: {e}") from e

    if not content.startswith(b"%PDF-"):
        raise InvalidInputError("Downloaded file is not a valid PDF document")

    uploads_dir = Path(UPLOADS_FOLDER)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    stem = _SAFE_FILENAME_RE.sub("_", filename_hint).strip("._") or "paper"
    target = uploads_dir / f"{stem}_{uuid.uuid4().hex[:8]}.pdf"
    target.write_bytes(content)
    return str(target)
