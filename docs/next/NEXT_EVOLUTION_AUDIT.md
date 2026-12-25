# Audit before the next evolution

Audited commit `fad4ba6` on `feat/initial-platform`, 25-26 December 2026, on Windows without Docker or Tesseract.

## Checks run

| Check | Result |
| --- | --- |
| Backend tests | 290 passed (first attempt ran none: the database was still recovering, see finding 2) |
| Browser tests | 11 passed, 1 skipped (doctor patient workspace: the fresh test database has no visit) |
| Ruff, TypeScript, ESLint, web build | passed |
| `npm audit` | no vulnerabilities |

Browser tests ran against a throwaway database, not the demo data.

## Findings

| # | Finding | Severity | State |
| --- | --- | --- | --- |
| 1 | `backend/run.py` replaced the `SECRET_KEY` in `.env` with a key written in the repository, and the web app listened on the whole network. Someone on the same network could forge a session | High | **Fixed**: the key comes from `.env` or is random per run; the web app listens on 127.0.0.1. A token signed with the old key now gets 401 |
| 2 | After a forced stop the database start failed, because the retry reused a half-started handle | Medium | **Fixed**; tested with a fake server, not by crashing a real one |
| 3 | 4 of 67 API routes have no backend test naming them: assistant tool list, mark notifications read, add department, health (by reading the tests, not measured coverage) | Low | Open |
| 4 | The browser test of the doctor workspace skips on a fresh database | Low | Open |
| 5 | Retrieval matches wording, not meaning | Limitation | Planned |
| 6 | Rate limits are held in one process | Limitation | Open |
| 7 | Uploaded reports are not encrypted on disk | Limitation | Open |

Finding 1 does not affect the Docker setup, which requires `SECRET_KEY`. The old commits still contain the old key; it is harmless once nothing accepts it.

## Inventory

**Implemented and verified** by automated tests: sign-in, roles, password change and reset; consent and access rules; overlap-safe booking; patient hub and timeline; doctor queue, pre-visit summary, drafts and approval; PDF upload, extraction, highlighting and review; assistant safety rules, sources and tools; analytics; single-session simulation; audit log; FHIR export; retention.

**Implemented, partly tested**: live model answers (tests run offline; the browser journey uses the live model, and Phase 11 measured 16 questions plus 8 to be declined); Hindi and Telugu (phrases complete, wording not reviewed by a speaker); voice input (tested with a stand-in, not a microphone).

**Implemented, not verified**: OCR for scanned reports (Tesseract not installed); Docker deployment; FHIR output against a validator.

**Missing**: see the gap analysis.

## Duplication and debt

No duplicate modules found. Before adding roles: the three roles are fixed by a database constraint and checked by role name in routes, so that changes first.
