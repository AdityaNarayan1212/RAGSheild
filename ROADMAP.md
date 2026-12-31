# RAGShield Roadmap

This page tracks the project in reviewable phases. Each completed phase has its own commit in the Git history and a short implementation note under `docs/`. Completion dates reflect the phase commit dates; future targets remain unscheduled until agreed.

## Completed

### Phase 1 — Project foundation

**Status:** Complete — 2026-10-21

**Delivered:** FastAPI application, health endpoint, dependency setup, environment example, repository structure, and starter tests.

### Phase 2 — Role-aware document search

**Status:** Complete — 2026-10-21

**Delivered:** Local employee and HR bearer-token roles, fictional Markdown documents, keyword search, and role-based source filtering.

### Phase 3 — Local audit logging

**Status:** Complete — 2026-10-21

**Delivered:** JSON Lines audit events for searches and denied authentication attempts, without recording credentials, queries, or document contents.

### Phase 4 — Local semantic retrieval

**Status:** Complete — 2026-10-21

**Delivered:** Ollama embeddings, persistent local Chroma storage, HR-only indexing, and role-filtered semantic search.

### Phase 5 — Local answer generation

**Status:** Complete — 2026-10-21

**Delivered:** Generate answers from authorized retrieved passages using a manually installed local Ollama model, return server-selected source references, and test role isolation and prompt-injection handling. The app does not download models automatically.

### Phase 6 — User interface and security review

**Status:** Complete — 2026-10-21

**Delivered:** Local React/Vite login, document chat, citations, security lab, and truthful runtime status; memory-only token handling; isolated synthetic fixtures and dataset validation; backend and frontend regression tests. Pytest, Vitest, dataset validation, and the frontend production build pass.

See [docs/phase-6.md](docs/phase-6.md) for implementation details, run commands, and limitations.

## In review

### Phase 7 — Retrieval relevance controls and project guide

**Status:** Implementation reviewed — 2026-12-31

**Delivered:** Optional `RAGSHIELD_MAX_COSINE_DISTANCE` filtering is applied consistently to semantic search and answer context. The default is unset to preserve behavior until an operator calibrates a cutoff. Added a project-wide guide covering architecture, phases, operation, and remaining work.

See [docs/phase-7.md](docs/phase-7.md) for configuration and review notes, and [docs/project-summary.md](docs/project-summary.md) for the complete project overview.

### Phase 8 — HR audit activity view

**Status:** Implementation reviewed — 2026-12-31

**Delivered:** Added a bounded HR-only API for reading recent audit metadata and a frontend activity view. The response is limited to existing timestamp, action, role, outcome, and count fields; malformed entries and extra fields are ignored.

See [docs/phase-8.md](docs/phase-8.md) for endpoint behavior, privacy boundaries, and review notes.

## Following progress

### Phase 9 — Deployment preparation

**Status:** In review — 2026-12-31

**Delivered:** Compose configuration, container images, dependency readiness endpoint and GitHub Actions checks. See [docs/phase-9.md](docs/phase-9.md) for setup and limits.

- Each phase is kept in its own commit so the GitHub commit history shows what changed at each step.
- Feature tasks can be tracked as GitHub Issues and grouped by phase with Milestones. Add due dates there when the schedule is known.
- Update this page when a phase starts, changes scope, or is completed.
