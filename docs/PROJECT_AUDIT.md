# Project audit (Phase 0)

Audit date: 2026-12-23

## Repository

`https://github.com/zeeshan-rgb/Hospital_Assistant` was **empty** when audited: no commits, no files.
There was no existing code, dependency or documentation to preserve or repair.

## Original report

`AI_Hospital_Assistant_Report_v3.pdf` is **not available** to this repository. Every requirement in
`REQUIREMENTS_TRACEABILITY.md` comes from the development roadmap / master prompt supplied by the
project owner, not from the original report. Add the report to `docs/` and re-map before submission.

## Development machine

| Tool | Status |
| --- | --- |
| Python 3.11, Node 24, Git | available |
| Docker | not installed: the Compose files cannot be verified here |
| PostgreSQL | provided for development and tests by the `pgserver` package (PostgreSQL 16 + pgvector) |
| Tesseract OCR | not installed: scanned-page OCR cannot be verified here |
| LLM API key | none configured: the assistant runs in extractive mode |

## Decisions

- Modular monolith: one FastAPI application, AI code isolated in `app/ai`.
- PostgreSQL everywhere (no SQLite fallback), so constraints behave the same in tests and deployment.
- Double booking is blocked by PostgreSQL exclusion constraints, not only by application checks.
- No external AI provider is required to run the system.
