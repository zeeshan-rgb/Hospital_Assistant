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
| Admin departments, appointment oversight | Done | add, edit, remove an unused one; cancel bookings; `e2e/modules.spec.ts` |
| Application configuration screen | Open | |
| PDF upload, validation, extraction | Done | `services/reports.py`; one report layout verified |
| OCR for scanned PDFs | Built | needs Tesseract; untested |
| RAG answers with citations, abstention | Done (offline and Groq demo questions) | `app/ai` |
| Approved medical knowledge sources | Open | demo text only |
| Semantic embeddings | Partial | local multilingual model beside word matching; half of reworded questions still missed |
| Symptom guidance | Done | *Visit preparation* screen; it collects, it does not rate; guidance text in English except emergencies |
| Multilingual | Partial | patient portal and safety messages in 3 languages, not checked by a native speaker; staff screens in English |
| Voice input and read aloud | Built | browser speech APIs; untested |
| Medication reminders | Done | from prescriptions; shown in app, no push |
| Doctor handover | Partial | written by the patient; not drafted by AI |
| Consent, export, deletion | Done | consent and export; `api/patient.py` |
| Notifications | Partial | in-app, including reminders a day before; no e-mail or SMS |
| FHIR mapping | Partial | patient bundle export (`services/fhir.py`), not validator-checked; rest is design |
| Docker Compose, backup | Built | unverified |
| Academic documentation package | Partial | `docs/report/`: report, DFD, UML, manual, slides (PDF), viva notes; title pages and literature survey are the owner's |
| Scribe with approval and consent | Done | `api/scribe.py`; real microphone not tried |
| Report comparison | Done | `api/compare.py`; values only, no judgement |
| Research library of approved sources | Done | `api/library.py`; no sources are shipped |
| Video visits | Done | tested with a simulated camera between two browser windows; no relay server |
| Simulated devices | Done | `api/devices.py`; labelled simulated |
| Theatre, blood, ambulance, incidents, equipment, purchasing, certificates, follow-up, care plans, trial list | Done (API) | `services/registers.py`; one register browser-tested |
| DICOM viewer | Partial | uncompressed greyscale only, opened locally, not stored |
