# Current architecture (as of Phase 0)

```mermaid
flowchart LR
  B[Browser: patient, doctor, admin] --> W[Next.js web app]
  W -- /api proxy --> A[FastAPI: auth, hospital workflows]
  A --> S[AI layer: safety, retrieval, answer]
  A --> D[(PostgreSQL + pgvector)]
  S --> D
  S -. optional .-> G[Groq API]
  A --> F[(PDF storage)]
```

## Assistant pipeline

1. Deterministic emergency rules (English, Hindi, Telugu). A match returns the emergency message.
2. Deterministic restricted-request rules (diagnosis, medicine, dose). A match returns a refusal.
3. Non-ASCII questions are translated to English for retrieval (needs Groq); rules run again.
4. pgvector returns candidates; a word-coverage gate drops weak matches. None left: abstain.
5. Groq answers from those passages with a strict JSON schema. An answer citing no retrieved passage
   is discarded. Without Groq, or on failure, the best passage is quoted.

Citation checking proves a cited passage was retrieved; it does **not** prove every sentence of a
generated answer is supported by it.

## Database

```mermaid
erDiagram
  users ||--o| patients : has
  users ||--o| doctors : has
  departments ||--o{ doctors : groups
  doctors ||--o{ availability : offers
  patients ||--o{ appointments : books
  doctors ||--o{ appointments : attends
  appointments ||--o| consultations : produces
  consultations ||--o{ prescriptions : contains
  prescriptions ||--o{ medication_reminders : schedules
  patients ||--o{ medical_records : uploads
  patients ||--o{ consents : grants
  patients ||--o{ handovers : sends
  patients ||--o{ ai_sessions : starts
  ai_sessions ||--o{ ai_messages : contains
  knowledge_documents ||--o{ knowledge_chunks : split_into
  users ||--o{ notifications : receives
  users ||--o{ audit_logs : acts
```

Overlapping appointments for a doctor or a patient are rejected by two exclusion constraints.

## Choices

- Modular monolith; AI code in `backend/app/ai`.
- Embeddings are offline word/trigram hashing: no model download, but it matches wording, not meaning.
- UI uses a few local Tailwind components rather than shadcn/ui.
- Rate limiting is in memory, so run one API process.

## FHIR R4 mapping (partly built, no ABDM integration)

`GET /api/export/fhir` gives a patient their own data as a Bundle of Patient, Appointment,
DocumentReference and Observation resources (`services/fhir.py`). It is not validated against a profile
and uses no code systems. The other rows below are design only.

| Table | FHIR resource |
| --- | --- |
| patients | Patient |
| doctors | Practitioner |
| departments | Organization |
| appointments | Appointment |
| consultations | Encounter |
| medical_records | DocumentReference (built) |
| extracted tests | Observation |
| prescriptions | MedicationRequest |

## Concierge tools (Phase 6)

`app/ai/tools.py` holds five tools: medicines, reports, appointments (with cancel) and booking.
Order for every message: emergency rule, restricted-request rule, tool patterns, then retrieval.
Fixed patterns choose the tool, not the model; tools read only the signed-in patient's rows and their
results are never sent to a model. Booking and cancelling are proposals: the confirm dialog calls the
ordinary appointment endpoints. Tool use is audited. Replies are not streamed, because a generated
answer is shown only after its citations are checked. Hindi and Telugu tool patterns are few and
unverified; with a model configured, other wordings are translated before matching.

## Intelligence Center (Phase 7)

`GET /api/admin/analytics` computes every figure from stored rows (`app/services/analytics.py`), for up to
366 days. Utilization is booked minutes out of offered minutes, excluding cancellations. Offered time
comes from each doctor's current weekly schedule, so it is approximate for past dates and ignores
holidays. Concierge figures count replies by kind and rating; no message text is returned. Charts are
plain HTML and CSS (no chart library).

## CareFlow Lab (Phase 8)

`app/services/simulation.py` is a seeded model of one outpatient session: booked patients with no-shows and
early or late arrival, Poisson walk-ins, one first-come queue, log-normal consultation length. It reads no
records and is not validated against a real clinic. `POST /api/admin/careflow/simulate` takes one or two
scenarios and 10 to 200 repeats. Scenarios and runs are not stored (the planned tables were not created);
the same inputs and seed reproduce a result, and results can be exported as CSV.

## Languages and voice (Phase 9)

The patient portal can be shown in English, Hindi or Telugu (`lib/strings.ts`, English text as the key).
Doctor and admin portals stay in English. Also still English: notifications, the command palette, server
error messages, timeline entries, reminder and consultation text, symptom-guidance replies other than the
emergency message and notice, document warnings, and date formatting. No native speaker has reviewed the
translations. Voice input uses the browser's speech service, which may send audio to its vendor; the
screen says so, and the text is never sent without pressing Send. Read-aloud picks the voice from the
reply's script and says so when the device has none. Voice is tested with a stand-in for the browser
service, not with a real microphone or installed voices.
