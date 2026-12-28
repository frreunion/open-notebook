# ResearchNotebook — Agent Rules

ResearchNotebook is a self-hosted Deep Learning & AI Research Workbench combining an experiment record ledger, arXiv/DOI/BibTeX management, cross-paper literature matrices, and a multi-provider AI knowledge base.

This file holds the project-wide rules every coding session needs. Component rules: [open_notebook/AGENTS.md](open_notebook/AGENTS.md) (backend — also covers `api/`, `commands/`, `prompts/`) and [frontend/AGENTS.md](frontend/AGENTS.md). Knowledge lives in the docs (see [Where to look](#where-to-look)) — read it on demand instead of guessing.

## Stack, ports, startup order

Three tiers: Next.js frontend (3000 / 8502) → FastAPI (5055) → SurrealDB (8000).

Start in this order — each tier depends on the one below:

1. `make database` — SurrealDB (API fails without it)
2. `make api` — FastAPI; **schema migrations run automatically on startup** (check logs)
3. `make worker-start` — surreal-commands worker. **Required**: matrix extraction, podcasts, embeddings and source processing are async jobs that silently queue forever without it
4. `make frontend` — UI (depends on the API for all data)

Or all at once: `make start-all` (status: `make status`, stop: `make stop-all`). First-time setup (`uv sync`, `npm install`, a `.env` with `SURREAL_URL=ws://127.0.0.1:8000/rpc`): [docs/quick-start.md](docs/quick-start.md).

## Commands

- Tests: `uv run pytest tests/`
- Python lint/format/typecheck: `uv run ruff check . --fix` · `uv run ruff format .` · `uv run python -m mypy .`
- Frontend (inside `frontend/`): `npm run lint` · `npm run test` · `npm run build`
- CI runs `uv run ruff check .`, `uv run ruff format --check .`, mypy, pytest and, in `frontend/`, `npm run lint`, `npm run test:coverage` and `npm run build`; all must pass
- Markdown link check: `python3 scripts/check_md_links.py`

## Hard rules

- **Async-first**: every DB query, graph invocation and AI call is `await`-ed. No sync DB access.
- **Never commit secrets.** Credentials are encrypted at rest and require `OPEN_NOTEBOOK_ENCRYPTION_KEY` to be set.
- Auth is a simple password middleware and CORS is open by default (limited to localhost and the same host while no password is set and `CORS_ORIGINS` is unset) — **dev defaults, not production hardening**.
- Product direction questions → [VISION.md](VISION.md).
- **Conventional Commits** for commits and PR titles (`fix(...): …`, `feat(...): …`, `docs: …`).
- Record notable user-visible changes in [CHANGELOG.md](CHANGELOG.md).

## Where to look

| Need | Location |
|---|---|
| Architecture, schema & API reference | [docs/architecture.md](docs/architecture.md) |
| Quick start & dev setup | [docs/quick-start.md](docs/quick-start.md) |
| Experiment Ledger guide | [docs/experiment-ledger.md](docs/experiment-ledger.md) |
| Papers & Literature Matrix guide | [docs/literature-matrix.md](docs/literature-matrix.md) |
| Cloud Run deployment guide | [docs/deployment-cloudrun.md](docs/deployment-cloudrun.md) |
| Product vision | [VISION.md](VISION.md) |
| Contribution & testing process | [CONTRIBUTING.md](CONTRIBUTING.md) |
| Security policy | [SECURITY.md](SECURITY.md) |
| Documentation index | [docs/index.md](docs/index.md) |
