from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from open_notebook.domain.paper_meta import (
    PaperMetadata,
    build_bibtex,
    extract_code_urls,
    generate_bib_key,
    parse_arxiv_id,
    parse_bibtex_entries,
    parse_doi,
    replace_source_citations_with_latex,
)


@pytest.fixture
def client():
    from api.main import app

    return TestClient(app, raise_server_exceptions=False)


class TestPaperMetaHelpers:
    def test_parse_arxiv_id_variants(self):
        assert parse_arxiv_id("2405.12345") == "2405.12345"
        assert parse_arxiv_id("arXiv:2405.12345v2") == "2405.12345v2"
        assert parse_arxiv_id("https://arxiv.org/abs/1706.03762") == "1706.03762"
        assert (
            parse_arxiv_id("https://arxiv.org/pdf/1706.03762v5.pdf") == "1706.03762v5"
        )
        assert parse_arxiv_id("cs/0112017") == "cs/0112017"
        assert parse_arxiv_id("not-an-id") is None

    def test_parse_doi_variants(self):
        assert parse_doi("10.1038/s41586-021-03819-2") == "10.1038/s41586-021-03819-2"
        assert (
            parse_doi("https://doi.org/10.1145/1234567.1234568.")
            == "10.1145/1234567.1234568"
        )
        assert (
            parse_doi("doi: 10.48550/arXiv.2401.00001") == "10.48550/arXiv.2401.00001"
        )
        assert parse_doi("invalid") is None

    def test_extract_code_urls_deduplicated(self):
        text = (
            "Code at https://github.com/org/repo.git and https://github.com/org/repo, "
            "weights on https://huggingface.co/org/model-7b."
        )
        urls = extract_code_urls(text)
        assert urls == [
            "https://github.com/org/repo",
            "https://huggingface.co/org/model-7b",
        ]

    def test_generate_bib_key_and_bibtex(self):
        key = generate_bib_key(
            ["Ashish Vaswani", "Noam Shazeer"], 2017, "Attention Is All You Need"
        )
        assert key == "vaswani2017attention"
        bib = build_bibtex(
            bib_key=key,
            title="Attention Is All You Need",
            authors=["Ashish Vaswani", "Noam Shazeer"],
            year=2017,
            venue="NeurIPS",
            arxiv_id="1706.03762",
        )
        assert "@inproceedings{vaswani2017attention," in bib
        assert "booktitle = {NeurIPS}" in bib
        assert "eprint = {1706.03762}" in bib

    def test_parse_bibtex_entries(self):
        raw = """
        @inproceedings{he2016deep,
          title = {{Deep Residual Learning for Image Recognition}},
          author = {Kaiming He and Xiangyu Zhang and Shaoqing Ren and Jian Sun},
          booktitle = {CVPR},
          year = {2016},
          doi = {10.1109/CVPR.2016.90}
        }
        """
        entries = parse_bibtex_entries(raw)
        assert len(entries) == 1
        assert entries[0]["bib_key"] == "he2016deep"
        assert entries[0]["year"] == 2016
        assert entries[0]["venue"] == "CVPR"
        assert len(entries[0]["authors"]) == 4

    def test_replace_source_citations_with_latex(self):
        text = (
            "Transformers [source:s1] [source:source:s2] outperform RNNs [source:s3]."
        )
        out = replace_source_citations_with_latex(
            text, {"source:s1": "vaswani2017", "source:s2": "devlin2019"}
        )
        assert (
            out
            == "Transformers \\cite{vaswani2017,devlin2019} outperform RNNs [source:s3]."
        )


class TestPapersApi:
    def test_export_latex_citations_endpoint(self, client):
        meta = PaperMetadata(
            id="paper_metadata:1",
            source="source:abc",
            bib_key="vaswani2017attention",
            bibtex="@inproceedings{vaswani2017attention,\n  title={Attention}\n}",
        )
        with patch(
            "api.routers.papers.PaperMetadata.get_for_notebook",
            new=AsyncMock(return_value=[meta]),
        ):
            res = client.post(
                "/api/papers/export-latex-citations",
                json={
                    "text": "Prior work [source:abc] shows gains.",
                    "notebook_id": "notebook:1",
                },
            )
        assert res.status_code == 200
        body = res.json()
        assert (
            body["latex_text"] == "Prior work \\cite{vaswani2017attention} shows gains."
        )
        assert "vaswani2017attention" in body["bibtex"]

    def test_import_arxiv_creates_source_and_metadata(self, client):
        mock_nb = MagicMock(id="notebook:1")
        mock_source = MagicMock(id="source:s1")
        mock_source.save = AsyncMock()
        mock_source.add_to_notebook = AsyncMock()
        mock_meta = MagicMock(
            id="paper_metadata:1",
            source="source:s1",
            arxiv_id="1706.03762",
            doi=None,
            authors=["Ashish Vaswani"],
            year=2017,
            venue="arXiv",
            abstract="Abstract",
            bib_key="vaswani2017attention",
            bibtex="@misc{vaswani2017attention}",
            code_urls=[],
            paper_tags=[],
            created=None,
            updated=None,
        )
        mock_meta.save = AsyncMock()

        with (
            patch(
                "api.routers.papers.Notebook.get", new=AsyncMock(return_value=mock_nb)
            ),
            patch(
                "api.routers.papers.fetch_arxiv_metadata",
                new=AsyncMock(
                    return_value={
                        "title": "Attention Is All You Need",
                        "authors": ["Ashish Vaswani"],
                        "year": 2017,
                        "venue": "arXiv",
                        "abstract": "Abstract",
                        "arxiv_id": "1706.03762",
                        "doi": None,
                        "url": "https://arxiv.org/abs/1706.03762",
                        "pdf_url": "https://arxiv.org/pdf/1706.03762.pdf",
                        "code_urls": [],
                        "bib_key": "vaswani2017attention",
                        "bibtex": "@misc{vaswani2017attention}",
                    }
                ),
            ),
            patch("api.routers.papers.Source", return_value=mock_source),
            patch("api.routers.papers.PaperMetadata", return_value=mock_meta),
            patch(
                "api.routers.papers.CommandService.submit_command_job",
                new=AsyncMock(return_value="command:123"),
            ),
        ):
            res = client.post(
                "/api/papers/import/arxiv",
                json={
                    "identifier": "1706.03762",
                    "notebook_id": "notebook:1",
                    "download_pdf": False,
                },
            )
        assert res.status_code == 200
        body = res.json()
        assert body["source_id"] == "source:s1"
        assert body["command_id"] == "command:123"
        assert body["metadata"]["bib_key"] == "vaswani2017attention"
