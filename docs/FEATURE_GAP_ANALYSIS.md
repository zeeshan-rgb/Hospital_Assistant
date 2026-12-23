# Feature gap analysis

Verdicts: **Keep**, **Improve**, **Refactor**, **Replace**, **Remove**. Nothing is being removed.

| Existing feature | Verdict | Reason |
| --- | --- | --- |
| Authentication, sessions, roles | Keep | tested; add reset flow later |
| Resource access rules and consent | Keep | tested, central to the design |
| Overlap-safe appointment booking | Keep | database-enforced |
| Appointment screens | Improve | calendar view, search, filters |
| PDF validation and row extraction | Improve | add positions, more layouts, OCR check |
| Records screen | Replace | becomes the split-view Document Lab |
| Retrieval and grounded answering | Improve | semantic embeddings, streaming, tools |
| Safety rules | Improve | wider evaluation set |
| Assistant screen | Replace | three-panel Care Concierge |
| Patient dashboard and timeline | Improve | filters, search, care team |
| Doctor history page | Refactor | split into queue, patient record and consultation workspace |
| Admin overview | Replace | becomes Hospital Intelligence Center |
| Audit, users, departments | Improve | filters, edit, pagination |
| UI components and styling | Replace | no tokens, dark mode or shared dialogs |
| Demo knowledge documents | Replace | needs approved, licensed sources from the owner |
| Docker Compose | Improve | verify on a machine with Docker |

## Missing for MEDINEXUS 360

| Capability | Phase |
| --- | --- |
| Design system, dark mode, command palette, notification centre, landing page | 1 |
| `DocumentExtraction`, pagination, fixes 2-5 | 2 |
| Patient hub: timeline filters, care team, symptom screen | 3 |
| Doctor copilot: queue, pre-visit summary, note drafts, approval | 4 |
| Document lab: viewer, source highlighting, review, export | 5 |
| Concierge: tool registry, confirmations, history search, feedback (done); streaming (not done) | 6 |
| Intelligence center: utilization, demand, cancellations, filters, export | 7 |
| CareFlow simulation engine, scenario comparison, methodology page (done); saved scenarios (not done) | 8 |
| Patient interface translation, voice handling (done); native-speaker review and device testing (not done) | 9 |
| FHIR export, password reset, retention script (done); ABDM, email verification (not done) | 10 |
| Evaluation sets, measured results, report, manual, slides (done); literature survey, institution format (owner) | 11 |
