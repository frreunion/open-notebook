from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse
from loguru import logger
from pydantic import BaseModel, Field

from api.command_service import CommandService
from api.routers._references import body_reference
from commands.source_commands import SourceProcessingInput
from open_notebook.database.repository import ensure_record_id
from open_notebook.domain.notebook import Asset, Notebook, Source
from open_notebook.domain.paper_meta import (
    PaperMetadata,
    build_bibtex,
    extract_code_urls,
    generate_bib_key,
    parse_bibtex_entries,
    replace_source_citations_with_latex,
)
from open_notebook.exceptions import (
    InvalidInputError,
    NotFoundError,
    OpenNotebookError,
)
from open_notebook.services.academic_fetcher import (
    detect_identifiers_from_text,
    download_pdf_to_uploads,
    fetch_arxiv_metadata,
    fetch_doi_metadata,
)
from open_notebook.utils.url_validation import validate_url

router = APIRouter()


class PaperMetadataResponse(BaseModel):
    id: str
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
    created: Optional[str] = None
    updated: Optional[str] = None


class PaperMetadataUpdateRequest(BaseModel):
    arxiv_id: Optional[str] = None
    doi: Optional[str] = None
    authors: Optional[List[str]] = None
    year: Optional[int] = None
    venue: Optional[str] = None
    abstract: Optional[str] = None
    bib_key: Optional[str] = None
    bibtex: Optional[str] = None
    code_urls: Optional[List[str]] = None
    paper_tags: Optional[List[str]] = None
    title: Optional[str] = None


class ArxivImportRequest(BaseModel):
    identifier: str = Field(..., description="arXiv ID or URL")
    notebook_id: Optional[str] = None
    download_pdf: bool = True
    embed: bool = True
    paper_tags: List[str] = Field(default_factory=list)


class DoiImportRequest(BaseModel):
    identifier: str = Field(..., description="DOI or doi.org URL")
    notebook_id: Optional[str] = None
    download_pdf: bool = True
    embed: bool = True
    paper_tags: List[str] = Field(default_factory=list)


class BibtexImportRequest(BaseModel):
    bibtex_content: str = Field(..., description="Raw .bib content")
    notebook_id: Optional[str] = None
    embed: bool = False
    paper_tags: List[str] = Field(default_factory=list)


class PaperImportResponse(BaseModel):
    source_id: str
    command_id: Optional[str] = None
    metadata: PaperMetadataResponse


class BibtexBatchImportResponse(BaseModel):
    imported: List[PaperImportResponse]
    count: int


class ExportLatexCitationsRequest(BaseModel):
    text: str
    notebook_id: Optional[str] = None
    source_ids: Optional[List[str]] = None


class ExportLatexCitationsResponse(BaseModel):
    latex_text: str
    bibtex: str
    mapped_keys: Dict[str, str]


def _to_response(meta: PaperMetadata) -> PaperMetadataResponse:
    return PaperMetadataResponse(
        id=str(meta.id or ""),
        source=str(meta.source),
        arxiv_id=meta.arxiv_id,
        doi=meta.doi,
        authors=meta.authors or [],
        year=meta.year,
        venue=meta.venue,
        abstract=meta.abstract,
        bib_key=meta.bib_key,
        bibtex=meta.bibtex,
        code_urls=meta.code_urls or [],
        paper_tags=meta.paper_tags or [],
        created=str(meta.created) if meta.created else None,
        updated=str(meta.updated) if meta.updated else None,
    )


async def _validate_urls(urls: List[str]) -> None:
    for url in urls:
        if not url or not url.strip():
            continue
        try:
            await validate_url(url, "paper_metadata")
        except ValueError as e:
            raise InvalidInputError(str(e)) from e


async def _queue_source_processing(
    source: Source,
    content_state: Dict[str, Any],
    notebook_ids: List[str],
    embed: bool,
) -> Optional[str]:
    command_input = SourceProcessingInput(
        source_id=str(source.id),
        content_state=content_state,
        notebook_ids=notebook_ids,
        transformations=[],
        embed=embed,
    )
    command_id = await CommandService.submit_command_job(
        "open_notebook",
        "process_source",
        command_input.model_dump(),
    )
    source.command = ensure_record_id(command_id)
    await source.save()
    return str(command_id)


@router.get("/papers/metadata", response_model=List[PaperMetadataResponse])
async def list_paper_metadata(
    notebook_id: Optional[str] = Query(None, description="Filter by notebook ID"),
):
    try:
        if notebook_id:
            records = await PaperMetadata.get_for_notebook(notebook_id)
        else:
            records = await PaperMetadata.get_all(order_by="updated desc")
        return [_to_response(item) for item in records]
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error listing paper metadata: {e}")
        raise OpenNotebookError("Failed to list paper metadata") from e


@router.get("/papers/metadata/{source_id}", response_model=PaperMetadataResponse)
async def get_paper_metadata(source_id: str):
    try:
        meta = await PaperMetadata.get_by_source(source_id)
        if not meta:
            raise NotFoundError(f"Paper metadata for {source_id} not found")
        return _to_response(meta)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error fetching paper metadata for {source_id}: {e}")
        raise OpenNotebookError("Failed to fetch paper metadata") from e


@router.put("/papers/metadata/{source_id}", response_model=PaperMetadataResponse)
async def upsert_paper_metadata(source_id: str, payload: PaperMetadataUpdateRequest):
    try:
        source = await Source.get(source_id)
        if not source:
            raise NotFoundError(f"Source {source_id} not found")

        if payload.code_urls:
            await _validate_urls(payload.code_urls)

        existing = await PaperMetadata.get_by_source(str(source.id))
        title = payload.title or source.title or "Untitled paper"
        authors = (
            payload.authors
            if payload.authors is not None
            else (existing.authors if existing else [])
        )
        year = (
            payload.year
            if payload.year is not None
            else (existing.year if existing else None)
        )
        venue = (
            payload.venue
            if payload.venue is not None
            else (existing.venue if existing else None)
        )
        abstract = (
            payload.abstract
            if payload.abstract is not None
            else (existing.abstract if existing else None)
        )
        arxiv_id = (
            payload.arxiv_id
            if payload.arxiv_id is not None
            else (existing.arxiv_id if existing else None)
        )
        doi = (
            payload.doi
            if payload.doi is not None
            else (existing.doi if existing else None)
        )
        bib_key = (
            payload.bib_key
            or (existing.bib_key if existing else None)
            or generate_bib_key(authors, year, title)
        )
        bibtex = payload.bibtex or build_bibtex(
            bib_key=bib_key,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            arxiv_id=arxiv_id,
            doi=doi,
        )
        code_urls = (
            payload.code_urls
            if payload.code_urls is not None
            else (existing.code_urls if existing else [])
        )
        paper_tags = (
            payload.paper_tags
            if payload.paper_tags is not None
            else (existing.paper_tags if existing else [])
        )

        if existing:
            existing.arxiv_id = arxiv_id
            existing.doi = doi
            existing.authors = authors
            existing.year = year
            existing.venue = venue
            existing.abstract = abstract
            existing.bib_key = bib_key
            existing.bibtex = bibtex
            existing.code_urls = code_urls
            existing.paper_tags = paper_tags
            await existing.save()
            return _to_response(existing)

        meta = PaperMetadata(
            source=str(source.id),
            arxiv_id=arxiv_id,
            doi=doi,
            authors=authors,
            year=year,
            venue=venue,
            abstract=abstract,
            bib_key=bib_key,
            bibtex=bibtex,
            code_urls=code_urls,
            paper_tags=paper_tags,
        )
        await meta.save()
        return _to_response(meta)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error saving paper metadata for {source_id}: {e}")
        raise OpenNotebookError("Failed to save paper metadata") from e


@router.post("/papers/import/arxiv", response_model=PaperImportResponse)
async def import_arxiv_paper(payload: ArxivImportRequest):
    try:
        notebook_ids: List[str] = []
        if payload.notebook_id:
            nb = await body_reference(Notebook.get(payload.notebook_id))
            if not nb:
                raise InvalidInputError("Notebook not found")
            notebook_ids.append(str(nb.id or payload.notebook_id))

        info = await fetch_arxiv_metadata(payload.identifier)

        source_asset: Asset
        content_state: Dict[str, Any]
        if payload.download_pdf:
            try:
                file_path = await download_pdf_to_uploads(
                    info["pdf_url"], f"arxiv_{info['arxiv_id']}"
                )
                source_asset = Asset(file_path=file_path, url=info["url"])
                content_state = {"file_path": file_path, "delete_source": False}
            except OpenNotebookError as dl_err:
                logger.warning(
                    f"PDF download failed for arXiv {info['arxiv_id']}, falling back to link source: {dl_err}"
                )
                source_asset = Asset(url=info["url"])
                content_state = {"url": info["url"]}
        else:
            source_asset = Asset(url=info["url"])
            content_state = {"url": info["url"]}

        source = Source(
            title=info["title"],
            topics=list(payload.paper_tags),
            asset=source_asset,
            full_text=info.get("abstract") or None,
        )
        await source.save()

        for nb_id in notebook_ids:
            await source.add_to_notebook(nb_id)

        command_id = await _queue_source_processing(
            source, content_state, notebook_ids, payload.embed
        )

        meta = PaperMetadata(
            source=str(source.id),
            arxiv_id=info["arxiv_id"],
            doi=info["doi"],
            authors=info["authors"],
            year=info["year"],
            venue=info["venue"],
            abstract=info["abstract"],
            bib_key=info["bib_key"],
            bibtex=info["bibtex"],
            code_urls=info["code_urls"],
            paper_tags=list(payload.paper_tags),
        )
        await meta.save()

        return PaperImportResponse(
            source_id=str(source.id),
            command_id=command_id,
            metadata=_to_response(meta),
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error importing arXiv paper {payload.identifier}: {e}")
        raise OpenNotebookError("Failed to import arXiv paper") from e


@router.post("/papers/import/doi", response_model=PaperImportResponse)
async def import_doi_paper(payload: DoiImportRequest):
    try:
        notebook_ids: List[str] = []
        if payload.notebook_id:
            nb = await body_reference(Notebook.get(payload.notebook_id))
            if not nb:
                raise InvalidInputError("Notebook not found")
            notebook_ids.append(str(nb.id or payload.notebook_id))

        info = await fetch_doi_metadata(payload.identifier)

        file_path: Optional[str] = None
        if payload.download_pdf and info.get("pdf_url"):
            try:
                file_path = await download_pdf_to_uploads(
                    info["pdf_url"], f"doi_{info['doi']}"
                )
            except OpenNotebookError as dl_err:
                logger.warning(
                    f"OA PDF download failed for DOI {info['doi']}, creating metadata source: {dl_err}"
                )

        if file_path:
            source_asset = Asset(file_path=file_path, url=info["url"])
            content_state: Optional[Dict[str, Any]] = {
                "file_path": file_path,
                "delete_source": False,
            }
            full_text = info.get("abstract") or None
        else:
            source_asset = Asset(url=info["url"])
            content_state = None
            parts = [info["title"]]
            if info.get("authors"):
                parts.append(f"Authors: {', '.join(info['authors'])}")
            if info.get("venue") or info.get("year"):
                parts.append(
                    f"Venue: {info.get('venue') or ''} ({info.get('year') or ''})"
                )
            if info.get("abstract"):
                parts.append(f"\nAbstract:\n{info['abstract']}")
            full_text = "\n".join(parts)

        source = Source(
            title=info["title"],
            topics=list(payload.paper_tags),
            asset=source_asset,
            full_text=full_text,
        )
        await source.save()

        for nb_id in notebook_ids:
            await source.add_to_notebook(nb_id)

        command_id: Optional[str] = None
        if content_state is not None:
            command_id = await _queue_source_processing(
                source, content_state, notebook_ids, payload.embed
            )
        elif payload.embed and source.full_text:
            try:
                command_id = await source.vectorize()
            except Exception as emb_err:
                logger.warning(
                    f"Embedding skipped for DOI source {source.id}: {emb_err}"
                )

        meta = PaperMetadata(
            source=str(source.id),
            arxiv_id=info["arxiv_id"],
            doi=info["doi"],
            authors=info["authors"],
            year=info["year"],
            venue=info["venue"],
            abstract=info["abstract"],
            bib_key=info["bib_key"],
            bibtex=info["bibtex"],
            code_urls=info["code_urls"],
            paper_tags=list(payload.paper_tags),
        )
        await meta.save()

        return PaperImportResponse(
            source_id=str(source.id),
            command_id=command_id,
            metadata=_to_response(meta),
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error importing DOI paper {payload.identifier}: {e}")
        raise OpenNotebookError("Failed to import DOI paper") from e


@router.post("/papers/import/bibtex", response_model=BibtexBatchImportResponse)
async def import_bibtex_papers(payload: BibtexImportRequest):
    try:
        entries = parse_bibtex_entries(payload.bibtex_content)
        if not entries:
            raise InvalidInputError("No valid BibTeX entries found")

        notebook_ids: List[str] = []
        if payload.notebook_id:
            nb = await body_reference(Notebook.get(payload.notebook_id))
            if not nb:
                raise InvalidInputError("Notebook not found")
            notebook_ids.append(str(nb.id or payload.notebook_id))

        imported: List[PaperImportResponse] = []
        for entry in entries:
            if entry.get("url"):
                try:
                    await validate_url(entry["url"], "bibtex_import")
                except ValueError:
                    entry["url"] = None

            parts = [entry["title"]]
            if entry.get("authors"):
                parts.append(f"Authors: {', '.join(entry['authors'])}")
            if entry.get("venue") or entry.get("year"):
                parts.append(
                    f"Venue: {entry.get('venue') or ''} ({entry.get('year') or ''})"
                )
            if entry.get("abstract"):
                parts.append(f"\nAbstract:\n{entry['abstract']}")

            source = Source(
                title=entry["title"],
                topics=list(payload.paper_tags),
                asset=Asset(url=entry["url"]) if entry.get("url") else None,
                full_text="\n".join(parts),
            )
            await source.save()

            for nb_id in notebook_ids:
                await source.add_to_notebook(nb_id)

            command_id: Optional[str] = None
            if payload.embed and source.full_text:
                try:
                    command_id = await source.vectorize()
                except Exception as emb_err:
                    logger.warning(
                        f"Embedding skipped for BibTeX source {source.id}: {emb_err}"
                    )

            code_urls = extract_code_urls(entry.get("abstract") or "")
            meta = PaperMetadata(
                source=str(source.id),
                arxiv_id=entry.get("arxiv_id"),
                doi=entry.get("doi"),
                authors=entry.get("authors") or [],
                year=entry.get("year"),
                venue=entry.get("venue"),
                abstract=entry.get("abstract"),
                bib_key=entry["bib_key"],
                bibtex=entry["bibtex"],
                code_urls=code_urls,
                paper_tags=list(payload.paper_tags),
            )
            await meta.save()
            imported.append(
                PaperImportResponse(
                    source_id=str(source.id),
                    command_id=command_id,
                    metadata=_to_response(meta),
                )
            )

        return BibtexBatchImportResponse(imported=imported, count=len(imported))
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error importing BibTeX entries: {e}")
        raise OpenNotebookError("Failed to import BibTeX entries") from e


@router.post(
    "/papers/metadata/{source_id}/enrich", response_model=PaperMetadataResponse
)
async def enrich_paper_metadata(source_id: str):
    try:
        source = await Source.get(source_id)
        if not source:
            raise NotFoundError(f"Source {source_id} not found")

        full_text = source.full_text or ""
        arxiv_id, doi = detect_identifiers_from_text(full_text)
        code_urls = extract_code_urls(full_text)

        info: Optional[Dict[str, Any]] = None
        if arxiv_id:
            try:
                info = await fetch_arxiv_metadata(arxiv_id)
            except OpenNotebookError as err:
                logger.warning(f"arXiv enrich lookup failed for {arxiv_id}: {err}")
        if info is None and doi:
            try:
                info = await fetch_doi_metadata(doi)
            except OpenNotebookError as err:
                logger.warning(f"DOI enrich lookup failed for {doi}: {err}")

        existing = await PaperMetadata.get_by_source(str(source.id))

        if info:
            merged_urls = list(
                dict.fromkeys([*(info.get("code_urls") or []), *code_urls])
            )
            if existing:
                existing.arxiv_id = info.get("arxiv_id") or existing.arxiv_id
                existing.doi = info.get("doi") or existing.doi
                existing.authors = info.get("authors") or existing.authors
                existing.year = info.get("year") or existing.year
                existing.venue = info.get("venue") or existing.venue
                existing.abstract = info.get("abstract") or existing.abstract
                existing.bib_key = info.get("bib_key") or existing.bib_key
                existing.bibtex = info.get("bibtex") or existing.bibtex
                existing.code_urls = merged_urls
                await existing.save()
                return _to_response(existing)

            meta = PaperMetadata(
                source=str(source.id),
                arxiv_id=info.get("arxiv_id"),
                doi=info.get("doi"),
                authors=info.get("authors") or [],
                year=info.get("year"),
                venue=info.get("venue"),
                abstract=info.get("abstract"),
                bib_key=info["bib_key"],
                bibtex=info["bibtex"],
                code_urls=merged_urls,
                paper_tags=[],
            )
            await meta.save()
            return _to_response(meta)

        title = source.title or "Untitled paper"
        authors = existing.authors if existing else []
        year = existing.year if existing else None
        venue = existing.venue if existing else None
        bib_key = (existing.bib_key if existing else None) or generate_bib_key(
            authors, year, title
        )
        bibtex = build_bibtex(
            bib_key=bib_key,
            title=title,
            authors=authors,
            year=year,
            venue=venue,
            arxiv_id=arxiv_id or (existing.arxiv_id if existing else None),
            doi=doi or (existing.doi if existing else None),
        )
        merged_urls = list(
            dict.fromkeys([*(existing.code_urls if existing else []), *code_urls])
        )
        if existing:
            existing.arxiv_id = arxiv_id or existing.arxiv_id
            existing.doi = doi or existing.doi
            existing.code_urls = merged_urls
            existing.bib_key = bib_key
            existing.bibtex = bibtex
            await existing.save()
            return _to_response(existing)

        meta = PaperMetadata(
            source=str(source.id),
            arxiv_id=arxiv_id,
            doi=doi,
            authors=authors,
            year=year,
            venue=venue,
            abstract=None,
            bib_key=bib_key,
            bibtex=bibtex,
            code_urls=merged_urls,
            paper_tags=[],
        )
        await meta.save()
        return _to_response(meta)
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error enriching paper metadata for {source_id}: {e}")
        raise OpenNotebookError("Failed to enrich paper metadata") from e


@router.get("/notebooks/{notebook_id}/bibtex")
async def export_notebook_bibtex(
    notebook_id: str,
    format: Literal["json", "raw"] = Query("json"),
):
    try:
        notebook = await Notebook.get(notebook_id)
        if not notebook:
            raise NotFoundError(f"Notebook {notebook_id} not found")

        records = await PaperMetadata.get_for_notebook(str(notebook.id or notebook_id))
        combined = "\n\n".join(r.bibtex.strip() for r in records if r.bibtex)
        if format == "raw":
            return PlainTextResponse(
                content=combined,
                media_type="application/x-bibtex",
                headers={
                    "Content-Disposition": 'attachment; filename="references.bib"'
                },
            )
        return {
            "notebook_id": str(notebook.id or notebook_id),
            "count": len(records),
            "bibtex": combined,
            "entries": [_to_response(r).model_dump() for r in records],
        }
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error exporting BibTeX for notebook {notebook_id}: {e}")
        raise OpenNotebookError("Failed to export BibTeX") from e


@router.post(
    "/papers/export-latex-citations", response_model=ExportLatexCitationsResponse
)
async def export_latex_citations(payload: ExportLatexCitationsRequest):
    try:
        if payload.notebook_id:
            records = await PaperMetadata.get_for_notebook(payload.notebook_id)
        elif payload.source_ids:
            meta_map = await PaperMetadata.get_for_sources(payload.source_ids)
            records = list(meta_map.values())
        else:
            records = await PaperMetadata.get_all()

        source_to_key = {str(r.source): r.bib_key for r in records if r.bib_key}
        latex_text = replace_source_citations_with_latex(payload.text, source_to_key)
        used_keys = {
            r.bib_key
            for r in records
            if f"\\cite{{{r.bib_key}" in latex_text or r.bib_key in latex_text
        }
        selected_records = [r for r in records if r.bib_key in used_keys] or records
        bibtex = "\n\n".join(r.bibtex.strip() for r in selected_records if r.bibtex)
        return ExportLatexCitationsResponse(
            latex_text=latex_text,
            bibtex=bibtex,
            mapped_keys=source_to_key,
        )
    except OpenNotebookError:
        raise
    except Exception as e:
        logger.error(f"Error exporting LaTeX citations: {e}")
        raise OpenNotebookError("Failed to export LaTeX citations") from e
