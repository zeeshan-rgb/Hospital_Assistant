# Requirements traceability

Source: the owner's roadmap / master prompt. The original university report was not available.
Status: **Done** (tested), **Built** (not tested), **Partial**, **Open**.

| Requirement | Status | Where / note |
| --- | --- | --- |
| Registration, login, roles | Done | `api/auth.py` |
| Patient dashboard, profile, timeline | Built | dashboard covered by journey; profile edit not |
| Appointment booking, cancel, reschedule, no overlaps | Done | `api/appointments.py`, migration |
| Doctor availability, patients, consultation | Done (API) | consultation and schedule screens not browser-tested |
| Admin statistics, users, approval, audit | Done | `api/admin.py` |
| Admin departments, appointment oversight | Partial | list and add only; no edit or delete, no admin cancel button |
| Application configuration screen | Open | |
| PDF upload, validation, extraction | Done | `services/reports.py`; one report layout verified |
| OCR for scanned PDFs | Built | needs Tesseract; untested |
| RAG answers with citations, abstention | Done (offline and Groq demo questions) | `app/ai` |
| Approved medical knowledge sources | Open | demo text only |
| Semantic embeddings | Partial | local multilingual model beside word matching; half of reworded questions still missed |
| Symptom guidance | Partial | API only, no screen; guidance text in English except emergencies |
| Multilingual | Partial | assistant safety messages in 3 languages; answers need Groq; interface is English |
| Voice input and read aloud | Built | browser speech APIs; untested |
| Medication reminders | Done | from prescriptions; shown in app, no push |
| Doctor handover | Partial | written by the patient; not drafted by AI |
| Consent, export, deletion | Done | consent and export; `api/patient.py` |
| Notifications | Partial | in-app only; no scheduled appointment reminders |
| FHIR mapping | Partial | patient bundle export (`services/fhir.py`), not validator-checked; rest is design |
| Docker Compose, backup | Built | unverified |
| Academic documentation package | Partial | `docs/report/`: report, DFD, UML, manual, slides (PDF), viva notes; title pages and literature survey are the owner's |
