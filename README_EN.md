<div align="center">

# ResearchNotebook — Deep Learning Research Workbench

**An open-source, self-hosted AI research platform connecting Literature Review, Paper Reproduction, Experiment Tracking, and Paper Writing**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg)](pyproject.toml)
[![Next.js](https://img.shields.io/badge/Frontend-Next.js-000000.svg)](frontend/package.json)
[![SurrealDB v2](https://img.shields.io/badge/Database-SurrealDB%20v2-FF00A0.svg)](docker-compose.yml)

[简体中文](README.md) · **English** · [Lightweight Live Demo](https://dl-paper-ledger.cloud.run) · [Documentation (ZH)](docs/index.md)

</div>

---

## Overview

Deep learning research workflows are often fragmented across PDF folders, ad-hoc spreadsheets, experiment trackers, and LaTeX editors. **ResearchNotebook** unifies a private multi-model AI knowledge base with structured tools purpose-built for AI/ML researchers:

- **Experiment Record Ledger**: Organize benchmark and ablation groups, track observed metrics against paper-reported baselines with automatic reproduction delta (`Δ`) computation, log hardware/GPU-hours/seeds/Git commits, import W&B/MLflow CSV or JSON runs, ingest runs from Python training scripts via webhook, and export publication-ready **LaTeX `booktabs` tables** (with automatic `\textbf{}` best, `\underline{}` second-best, `\checkmark` ablations, and `\cite{}` keys).
- **arXiv / DOI / BibTeX Management**: One-click metadata fetch from arXiv IDs/URLs and DOIs, automatic GitHub/Hugging Face code URL extraction, unified `bib_key` management, `.bib` export, and automatic `[source:id]` → `\cite{bib_key}` conversion for notes.
- **Cross-Paper Literature Matrix**: Compare papers side by side across 8 AI/DL default columns (Motivation, Method, Backbone, Datasets, Key Results, Ablation, Limitations, Code) plus custom columns, with background AI batch extraction, evidence quote provenance, manual cell locking, Related Work drafting, and LaTeX/Markdown/CSV exports.
- **Private Multi-Model Knowledge Base**: Hybrid full-text + vector search over papers, notes, web pages, and audio/video; optional injection of experiment ledger context into notebook chat; encrypted credential storage supporting OpenAI, Anthropic, Google Gemini, DeepSeek, Ollama, and OpenAI-compatible endpoints.

---

## Feature Highlights

| Module | Capabilities |
| --- | --- |
| **Experiment Ledger** | Experiment groups, automatic paper-vs-reproduced `Δ`, ablation toggle matrix, hyperparameters/seed/hardware/GPU-hours/Git SHA, run cloning, grounded analysis drafting |
| **Automated Ingestion** | W&B / MLflow CSV & JSON batch import, Python training webhook & copyable logger snippet, AI baseline metric extraction from paper sources |
| **Publication Exports** | One-click LaTeX `booktabs` tables (`\textbf{}` / `\underline{}` / `\checkmark` / `\cite{}`), Markdown tables, CSV exports, and `references.bib` |
| **Academic Metadata** | arXiv & DOI metadata resolver, official code repo link extraction, BibTeX parser/exporter, citation key conversion |
| **Literature Matrix** | 8 default AI/DL dimensions, custom columns, async AI batch extraction, cell-level locking, evidence quotes, Related Work drafting |
| **Knowledge & Chat** | Multi-provider LLM/Embedding/TTS/STT support, LangGraph workflows, experiment-aware chat context, multi-speaker podcast generation |

---

## Architecture

```mermaid
flowchart LR
    U["Researcher Browser"] --> FE["Next.js Web UI (:8502)\nLedger · Matrix · Papers · Chat"]
    FE -->|"/api/* rewrite proxy"| API["FastAPI Backend (:5055)\nPapers · Experiments · Matrix · Chat"]
    API --> DB[("SurrealDB v2\nStructured Records + Vector Index")]
    API --> CK[("SQLite Checkpoints\nLangGraph Conversation State")]
    API --> WK["Async Worker\nBatch Matrix Extraction · Ingestion · Podcasts"]
    WK --> DB
    API --> EXT["External Academic & AI Services\narXiv · Crossref · LLM / Embedding Providers"]
    WK --> EXT
```

---

## Quick Start

### 1. Docker Compose (Recommended)

```bash
git clone https://github.com/frreunion/open-notebook.git
cd open-notebook
cp .env.example .env
# Generate a 32-byte encryption key and set OPEN_NOTEBOOK_ENCRYPTION_KEY in .env
openssl rand -hex 32
docker compose up -d
```

Open `http://localhost:8502` and configure your AI provider credentials under **Manage → Models**.

### 2. Single-Container Build

```bash
docker build --target single -t research-notebook:single .
docker run -d --name research-notebook \
  -p 8502:8502 \
  -e OPEN_NOTEBOOK_ENCRYPTION_KEY="$(openssl rand -hex 32)" \
  -e API_URL="/api" \
  -v "$(pwd)/notebook_data:/app/data" \
  -v "$(pwd)/surreal_data:/mydata" \
  research-notebook:single
```

### 3. Google Cloud Run Deployment

This repository includes ready-to-use Cloud Run deployment artifacts ([Dockerfile.cloudrun](Dockerfile.cloudrun), [cloudbuild.cloudrun.yaml](cloudbuild.cloudrun.yaml), [scripts/cloudrun-entrypoint.sh](scripts/cloudrun-entrypoint.sh)) with Cloud Storage persistence and Secret Manager integration. See [docs/deployment-cloudrun.md](docs/deployment-cloudrun.md) for the full walkthrough.

### 4. Local Development & Verification

```bash
uv sync
cd frontend && npm ci && cd ..

# Backend checks
uv run ruff check .
uv run python -m mypy .
uv run pytest tests/

# Frontend checks
cd frontend && npm run lint && npm run test && npm run build
```

---

## Documentation

- [Documentation Index (ZH)](docs/index.md)
- [Quick Start & Configuration (ZH)](docs/quick-start.md)
- [Experiment Ledger Guide (ZH)](docs/experiment-ledger.md)
- [Papers, BibTeX & Literature Matrix Guide (ZH)](docs/literature-matrix.md)
- [Google Cloud Run Deployment Guide (ZH)](docs/deployment-cloudrun.md)
- [Architecture & API Reference (ZH)](docs/architecture.md)
- [Vision](VISION.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

---

## License & Acknowledgments

Released under the [MIT License](LICENSE).

Built as a customized fork on top of the MIT-licensed [open-notebook](https://github.com/lfnovo/open-notebook) project.
