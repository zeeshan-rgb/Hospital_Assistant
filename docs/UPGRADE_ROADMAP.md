# Upgrade roadmap

Each phase ends with tests run, documents updated and a commit, then a review by the owner.

| Phase | Deliverable | State |
| --- | --- | --- |
| 0 | Audit, gap analysis, target architecture | Done |
| 1 | Design system, app shell, landing and sign-in | Done |
| 2 | Backend foundation: fixes, pagination, extraction positions, linting | Done |
| 3 | Patient Intelligence Hub | Done |
| 4 | Doctor Copilot | Done |
| 5 | Medical Document Lab | Done; OCR still unverified |
| 6 | AI Care Concierge and controlled tools | Done, without token streaming |
| 7 | Hospital Intelligence Center | Done |
| 8 | CareFlow Simulation Lab | Done; scenarios are not saved |
| 9 | Multilingual and voice | Patient portal done; wording and real-microphone use unverified |
| 10 | Security, interoperability, integration | Done: password reset, retention script, headers, FHIR export. No external system is connected |
| 11 | Evaluation, deployment, academic report | Evaluation and documents done; Docker deployment unverified |

The UI addendum asks for patient dashboard, concierge and document lab first: that is phases 3, 5 and 6.

## Needed from the owner

The original report; approved medical sources; a machine with Docker for deployment checks.
