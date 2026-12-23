# Viva preparation

Read the code behind each answer before the viva; be ready to open the file named.

**What problem does it solve?** Patients, doctors and administrators use separate tools or paper. This puts
booking, records, consultation and health information in one place, with an assistant that only answers
from approved documents.

**What is RAG and why use it?** Retrieval-augmented generation: find relevant passages first, then let the
model write only from them. It makes the source visible and lets the system decline when nothing is found.
(`backend/app/ai`)

**Can it hallucinate?** Yes, a generated sentence could still be wrong. An answer without a citation of a
retrieved passage is discarded, but a citation does not prove every sentence is supported.

**Are your embeddings semantic?** No. They are hashed words and character triples, so they match wording,
not meaning. That is why some questions are declined although the answer exists. A semantic model is
the first improvement.

**How are emergencies handled?** Fixed patterns run before any model. They are not clinician-reviewed.
On phrasing they had not been fixed against, they caught 11 of 16; see [EVALUATION](EVALUATION.md).

**Why rules instead of a model for safety?** Rules are predictable, testable, work without internet and
cannot be talked out of their behaviour. Their weakness is wording they do not list.

**How is double booking prevented?** PostgreSQL exclusion constraints reject overlapping times for a doctor
or a patient, so two simultaneous requests cannot both succeed. (`alembic/versions/0001_initial_schema.py`)

**How are passwords stored?** Argon2 hashes. The session is a signed token in an HttpOnly, SameSite cookie;
logout or a password change raises a version number that invalidates old tokens.

**How do you stop one patient seeing another's data?** Every endpoint resolves the patient from the session,
not from the request. A doctor needs an appointment with the patient, and consent to see reports.

**Does the assistant access the database?** Fixed patterns pick a tool; the tool reads only the signed-in
patient's rows. The model never queries the database, and tool results are not sent to it.

**What goes to Groq?** Questions and retrieved passages. With separate consent, a doctor's summary also
sends visit reasons, notes and shared values, with names, email and phone numbers removed. Other
identifying text is not detected, so only invented data is used.

**How was it tested?** Backend tests, browser tests in Microsoft Edge with accessibility scans, and the
evaluation set. Know the current numbers from [EVALUATION](EVALUATION.md).

**Is the simulation accurate?** It is a seeded queueing model, not validated against a real clinic. It
compares setups under stated assumptions.

**What would you do next?** Licensed and clinician-reviewed sources, semantic embeddings, clinician review
of safety rules, more report layouts and scanned pages, email verification, encryption at rest.

**What did AI tools do in this project?** Answer truthfully according to your institution's rules. The code,
documents and evaluation cases were produced with an AI coding assistant under your direction.
