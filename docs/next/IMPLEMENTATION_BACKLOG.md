# Implementation backlog

In order. Each item is done only with screen, endpoint, stored data, authorization, tests, a browser check and updated documents.

## A. Foundation

| # | Item | Accepted when |
| --- | --- | --- |
| A1 | Permission table and ten roles (migration) | every route is tested against every role |
| A2 | Workspace shell per role, `FEATURES` switches | a disabled module is refused by the API, not only hidden |
| A3 | Synthetic hospital generator with reset | same seed gives the same data; every record is marked synthetic |

A1-A3 are done. Module screens for nursing, laboratory, pharmacy, billing and caregivers come with their
own items below; until then those portals say so.

## B. One patient, one connected hospital

| # | Item | Accepted when |
| --- | --- | --- |
| B1 | Visits, stages, event log | an illegal stage move is refused |
| B2 | Reception: registration, duplicates, token, QR check-in | two check-ins cannot take one token |
| B3 | Queues and waiting-room board | the board shows tokens, never names or reasons |
| B4 | Nursing intake and vitals | every entry has author and time; edits keep history |
| B5 | Doctor lab orders, referrals, discharge | only an approved doctor in a relationship can create them |
| B6 | Laboratory: sample to verified result | a patient sees only verified results |
| B7 | Pharmacy: stock, batches, dispensing | no dispensing without a prescription, from expired stock or below zero |
| B8 | Billing from visit events | totals are computed by the server; duplicate lines are flagged |
| B9 | Wards and beds | one bed cannot hold two patients (database constraint) |
| B10 | Caregiver grants | expiry and revocation take effect on the next request |
| B11 | End-to-end browser test of the whole journey | passes from registration to discharge |

B5-B7 are done (`backend/tests/test_care.py`, `frontend/e2e/care.spec.ts`). A discharge summary is tied to a
visit; admission and bed discharge belong to B9. Purchase orders and returns are not built.

B8-B11 are done (`backend/tests/test_wards_billing.py`, `frontend/e2e/care.spec.ts`). Billing covers one visit
at a time, with no tax, discount or refund.

D1-D2 are done (`backend/tests/test_twin.py`, `frontend/e2e/twin.spec.ts`). The engine is our own event loop
(`backend/app/services/twin.py`), not SimPy, so nothing new had to be installed.

C1 and C3 are done (`backend/tests/test_agents.py`, `frontend/e2e/governance.spec.ts`). C2 is done
(`backend/tests/test_semantic.py`, `backend/evaluation/results_retrieval.json`); half of the unseen reworded
questions are still missed.

B1-B4 are done (`backend/tests/test_visits.py`, `frontend/e2e/arrival.spec.ts`). Nursing handover, a kiosk
and waiting-time estimates were not part of them and are not built.

C4-C5, D3-D5 and most of E are done (`backend/tests/test_completion.py`, `frontend/e2e/modules.spec.ts`).
Not built from E: a kiosk screen. The DICOM viewer reads uncompressed greyscale files only.

## C. Intelligence

| # | Item | Accepted when |
| --- | --- | --- |
| C1 | Agent registry, orchestrator, traces | a tool call outside an agent's scope is refused and recorded |
| C2 | Semantic retrieval | before and after figures on the existing question sets |
| C3 | Governance console | figures come from stored runs; no record text shown |
| C4 | Scribe from a synthetic transcript | no record without doctor approval and recorded consent |
| C5 | Document history comparison | each value links to its page |

## D. Innovation and reach

| # | Item | Accepted when |
| --- | --- | --- |
| D1 | Digital twin | same seed gives the same result; assumptions saved with every run |
| D2 | Experiments: saved, repeated, sensitivity, CSV and PDF | export reproduces the screen |
| D3 | Research library | only approved sources are searched |
| D4 | Telehealth | two browsers see each other on one network |
| D5 | Simulated devices | gaps shown; no judgement of values |

## E. Later, only if time remains

Referral follow-up, certificates, incidents, equipment, operation theatre, blood bank, ambulance, procurement, DICOM viewer, chronic care, trial registry.

## Needed from the owner

Deadline and team size; approved medical sources; a machine with Docker; Tesseract for OCR checks.
