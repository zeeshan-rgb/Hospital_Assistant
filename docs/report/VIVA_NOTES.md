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

**Are your embeddings semantic?** Partly. A passage is found by word matching (hashed words and character
triples) or by meaning (a small multilingual model that runs on this computer). On 22 new reworded questions the
correct passage came first for 2 with words only and 11 with both, so half are still missed.

**What are the ten roles?** Patient, doctor, administrator, receptionist, nurse, laboratory technician,
pharmacist, billing officer, operations manager and caregiver. A route asks for a permission, never a role name
(`backend/app/permissions.py`), and a test tries every route against every role.

**Are your AI agents autonomous?** No. Fixed rules route a question, each agent has its own list of tools, and a
call outside it is refused and recorded (`backend/app/ai/agents.py`).

**What is the digital twin?** A simulation of the hospital with stated assumptions and a random seed. It is not
connected to real patients and is not a forecast (`backend/app/services/twin.py`).

**Does the scribe write records?** No. It proposes a note from a transcript, with the patient's consent. The doctor
approves it into a draft and signs separately.

**Are the monitor readings real?** No. They are generated from a seed and labelled simulated on screen.

**How does the video visit work?** WebRTC. The server only passes the connection details; picture and sound go
between the browsers. There is no relay server, so both must be able to reach each other.

**Is blood matching done by the software?** No. It issues only units of the identical group recorded on the
request. Compatibility is a clinical decision the software does not make.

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

**What would you do next?** Licensed and clinician-reviewed sources, a better embedding model tested on more
questions, clinician review of safety rules, more report layouts and scanned pages, email verification,
encryption at rest, a relay server for video.

**What did AI tools do in this project?** Answer truthfully according to your institution's rules. The code,
documents and evaluation cases were produced with an AI coding assistant under your direction.
