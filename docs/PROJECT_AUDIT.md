# Project audit (MEDINEXUS 360, Phase 0)

Date: 2026-12-23. Audited: branch `feat/initial-platform`. Product identity: **MEDINEXUS 360**.
Academic title: *AI Hospital Assistant: An Intelligent AI-Powered Healthcare Platform*.

## Measured baseline

| Check | Result |
| --- | --- |
| Backend tests (`pytest`, PostgreSQL 16 + pgvector) | 118 passed |
| Frontend type check | clean |
| End-to-end journey (Edge) | 1 passed |
| Live Groq answers (6 demo questions) | 4 answered with a source, 2 declined as intended |
| Docker Compose | not verified (Docker not installed) |
| OCR | not verified (Tesseract not installed) |

## Defects and technical debt found

| # | Finding | Effect | Planned |
| --- | --- | --- | --- |
| 1 | Cancel (doctor), delete report, delete conversation, export and "mark read" have no error handling | button appears to do nothing on failure | Phase 1 |
| 2 | Two consultations saved at once for one appointment hit a unique constraint unhandled | server error instead of a message | Phase 2 |
| 3 | Slot listing does not check that the doctor account is active | deactivated doctor shows slots; booking is still refused | Phase 2 |
| 4 | No pagination; users capped at 500, appointments at 200 | older rows invisible | Phase 2 |
| 5 | Future dates of birth accepted | bad data | Phase 2 |
| 6 | Rate limiting is held in process memory | one API process only | Phase 10 |
| 7 | Embeddings are lexical hashing | misses paraphrases | Phase 6 |
| 8 | PDF extraction stores no word positions | cannot highlight a value on the page | Phase 5 |
| 9 | PDF shown with the browser's built-in viewer | no highlight, search or consistent mobile view | Phase 5 |
| 10 | No password reset or email verification | not usable beyond a demo | Phase 10 |
| 11 | Symptom guidance has an API and no screen | unreachable feature | Phase 3 |
| 12 | Safety rules are keyword patterns, not clinician-reviewed | phrasing can slip past | Phase 6 |
| 13 | No lint step or frontend component tests | regressions found late | Phase 2 onwards |
| 14 | Behind the web proxy all users share one login limit (10 per 5 minutes) unless `TRUST_PROXY` is set | a live demo that switches accounts often can be locked out | Phase 2 |

Finding 1 was fixed in Phase 1. In Phase 10, password reset (part of finding 10) was added; email
verification and finding 6 remain.

## Context

The original university report has not been provided; requirements come from the owner's roadmap and
upgrade prompts. Knowledge documents are demonstration text, not clinically reviewed.

## Phase 2 update (2026-12-23)

Fixed: findings 2, 3, 4, 5 and 14. Finding 13: ESLint and Ruff added; component tests are still missing.
Finding 8: each extracted row now stores its page rectangle (`box`, inside the existing extraction JSON);
reports uploaded before this change have none. A separate extraction table waits for Phase 5.

Checks: 124 backend tests, 7 browser tests (6 in one run, the journey rerun after correcting its
assertion), Ruff and ESLint clean.

## Phase 3 update

Finding 11 fixed: symptom guidance has a screen (Visit preparation). Timeline entries now name their
source, and `/care-team` lists the patient's doctors with what each may read.

## Phase 5 update

Findings 8 and 9 fixed: pages are rendered by the server and each value is highlighted on the original.
The owner can mark a value as matching or record what the page really says; the extracted text is kept.
Still open: OCR is not verified (no Tesseract here), and extraction is tested against one synthetic
report plus line-level cases, not the planned ten documents (Phase 11).
