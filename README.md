# MEDINEXUS 360

*AI Hospital Assistant: An Intelligent AI-Powered Healthcare Platform.* Upgrade progress: [roadmap](docs/UPGRADE_ROADMAP.md).

An academic major project: a hospital platform with patient, doctor and admin portals, appointment
booking, medical report extraction and a source-grounded health education assistant.

**It is not a medical device.** It does not diagnose, triage or prescribe. Use synthetic data only.

## Run locally (no Docker needed)

Needs Python 3.11 and Node 20 or newer. Keep the project in a short path such as `D:\Hospital_Assistant`.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm --prefix frontend install
Copy-Item .env.example .env
```

Start the API (database, migrations and demo data are set up automatically):

```powershell
.\.venv\Scripts\python backend\run.py
```

In a second terminal, start the web app:

```powershell
npm --prefix frontend run build
```

```powershell
npm --prefix frontend start
```

Open http://localhost:3000. API documentation is at http://localhost:8010/api/docs.

### Demo accounts (synthetic, local only)

Password for all: `Demo-Pass-2026!`

| Role | Email |
| --- | --- |
| Patient | patient@demo.example.com |
| Doctor | asha@demo.example.com, imran@demo.example.com |
| Admin | admin@demo.example.com |
| Receptionist | reception@demo.example.com |
| Operations manager | operations@demo.example.com |
| Nurse, lab, pharmacy, billing, caregiver | nurse@, lab@, pharmacy@, billing@, caregiver@demo.example.com |

An administrator adds more staff on the Users page. Set `FEATURES`
in `.env` to switch departments off.

### A patient's arrival

1. **Front desk** (`reception@`): *Register and walk-in* finds or registers a patient and adds them to a
   doctor's queue. A patient with an appointment today is checked in from *Today*, by button or by the code
   shown on the patient's *Appointments* page (a USB QR scanner types it in; the camera is not used).
2. **Nurse** (`nurse@`): *Intake* records vitals and notes, then sends the patient to the waiting room.
3. **Doctor**: *Arrived* lists who is waiting; *Call in*, then record the consultation as usual.

*Waiting room* shows token numbers only, for a screen patients can see. Tokens follow arrival order; nothing
ranks patients by how ill they are, so an emergency must be handled by staff directly, not through the queue.

Not built: a self-service kiosk, waiting-time estimates, and arrivals in the generated synthetic hospital.

### Orders, laboratory and pharmacy

1. **Doctor**: on a patient's *Orders* tab, order a test or refer. After the consultation, sign a discharge summary.
2. **Laboratory** (`lab@`): collect the sample, enter the values, then verify. The patient sees a result only
   after verification, on *Tests and care*.
3. **Pharmacy** (`pharmacy@`): pick a batch and quantity for a prescription. Expired stock, stock below zero and
   a finished prescription are refused; a stock name that differs from the prescription must be confirmed.

The test list and reference ranges are invented demonstration values, and the stock is invented. Nothing marks a
result as abnormal or calculates a dose.

### Beds, bills and caregivers

1. **Doctor**: admit from the *Orders* tab; after signing the discharge summary, *Discharge from bed*.
2. **Nurse**: *Wards* shows every bed and moves a patient.
3. **Billing** (`billing@`): *Make bill* collects the consultation, verified tests, dispensed medicines and bed
   days. Prices are invented and set in `backend/app/services/billing.py`; no money moves.
4. **Patient**: on *Profile & privacy*, share appointments, tests or bills with a caregiver for a set time.
5. **Caregiver** (`caregiver@`): sees only what was shared, until it expires or is withdrawn.

### Digital twin

For the operations manager or admin, *Digital twin* simulates a hospital day as a chain of queues:
registration, nursing, consultation, laboratory, pharmacy and beds. An experiment is saved with its
assumptions and seed, can be repeated and compared with another, shows which single change would matter most,
and exports to CSV and PDF. It reads no patient records; its figures are simulated, not predictions.

### Agents and governance

The assistant is split into scoped agents with a rule-based orchestrator (`backend/app/ai/agents.py`): safety,
appointments, records, medication, education and drafting. A tool runs only through a gateway that refuses one
outside the agent's scope and records the refusal. *AI governance* (admin) shows each agent's scope, runs,
refusals, latency and tokens, the recent runs, patient ratings and the stored evaluation results. No question,
answer or record text is stored in these figures.

### Search by meaning

The assistant matches a question to approved passages by shared words. With a small multilingual model on the
machine it also matches by meaning. Download it once (about 0.22 GB, Apache-2.0), then restart:

```powershell
cd backend; ..\.venv\Scripts\python -m scripts.get_model
```

The application never downloads it by itself; without it, or with `SEMANTIC_SEARCH=false`, only words are
matched. Compare the two with `python -m evaluation.run --retrieval`. Correct passage first, on 26-12-2026:

| Questions | Words only | Words and meaning |
| --- | --- | --- |
| Used to choose the threshold (26 answerable) | 19 | 23 |
| Unseen, reworded (22 answerable) | 2 | 11 |

Both declined all 14 unanswerable questions in each set. The sets are small and written by the project, so read
them as a comparison, not as an accuracy rate.

### A larger synthetic hospital

Stop the app, then build a hospital with more doctors, patients and six weeks of visits. It has its own
database, so the demo data is left alone. The same seed, scenario and `--date` give the same hospital,
and running it again resets it. Scenarios: `normal`, `busy`, `cancellations`.

```powershell
cd backend; ..\.venv\Scripts\python -m scripts.generate --seed 1 --scenario busy; cd ..
```

```powershell
.\.venv\Scripts\python backend\run.py --synthetic
```

A sample report for upload is at `data/synthetic_seed_data/sample_lab_report.pdf`.

## Further modules

| Module | Where | Notes |
| --- | --- | --- |
| Scribe | doctor, Consultation tab | needs the patient's transcription consent; the doctor approves into an unsigned draft |
| Compare reports | patient; doctor's Reports tab | values as printed, each linked to its page |
| Research library | doctor and admin | searches only sources an admin approved; none are shipped |
| Video visit | patient and doctor, from the appointment | browser to browser, no relay server: one computer or network; needs localhost or https |
| Simulated monitors | nurse, Wards | generated readings, labelled simulated |
| Registers | staff, *Registers* | theatre, blood, ambulance, incidents, equipment, purchasing, returns, handover, certificates, follow-up, care plans, trial list, emergency-access drill |
| Image viewer | doctor | uncompressed greyscale DICOM, opened on the computer, not uploaded; not for diagnosis |

## Language model (Groq)

Put your key in `.env` as `GROQ_API_KEY=...` and restart the API. The model is `openai/gpt-oss-120b`;
change it with `LLM_MODEL` (it must support strict JSON schema output). Without a key the assistant
quotes passages from the knowledge base, in English. Questions and retrieved passages are sent to
Groq, so never enter real patient information.

## Tests

```powershell
.\.venv\Scripts\python -m pytest backend\tests -c backend\pytest.ini
```

With both servers running (uses the installed Microsoft Edge):

```powershell
npm --prefix frontend run test:e2e
```

## Project report and evaluation

`docs/report/` holds the [report](docs/report/PROJECT_REPORT.md), [evaluation](docs/report/EVALUATION.md),
[user manual](docs/report/USER_MANUAL.md), [viva notes](docs/report/VIVA_NOTES.md) and slides. To rebuild
them (the Word files need `pip install python-docx`):

```powershell
node docs/report/diagrams.mjs
```

```powershell
python docs/report/build_docx.py
```

```powershell
node docs/report/slides.mjs
```

## Old data

From `backend`, count what is older than the given ages; add `--apply` to delete it:

```powershell
..\.venv\Scripts\python -m scripts.retention --conversation-days 90 --audit-days 365
```

## Docker (not yet verified)

Set `SECRET_KEY` and `POSTGRES_PASSWORD` in `.env`, then:

```powershell
docker compose up --build -d
```

```powershell
docker compose exec api python -m scripts.seed
```

The seed command creates the demo accounts above, so run it only on a demonstration machine.

Back up the database and restore it (run in a shell, not with PowerShell redirection, which corrupts dumps):

```powershell
docker compose exec db pg_dump -U hospital -Fc -f /tmp/hospital.dump hospital; docker compose cp db:/tmp/hospital.dump .
```

```powershell
docker compose cp hospital.dump db:/tmp/hospital.dump; docker compose exec db pg_restore -U hospital -d hospital --clean --if-exists /tmp/hospital.dump
```

Uploaded PDFs live in the `records` volume and must be backed up with the database.

## Adding approved documents

See the header format in `backend/app/ai/ingest.py`, place files in `knowledge_base/documents`, then
run `python -m app.ai.ingest ../knowledge_base/documents` from `backend` with `DATABASE_URL` and
`SECRET_KEY` set. The three included documents are **demonstration text written for this project and
not clinically reviewed**. Replace them with properly licensed, approved sources before presenting.

## Troubleshooting

- *File name too long / venv fails:* move the project to a shorter path.
- *Port in use:* the API uses 8010 (set `PORT` and `BACKEND_URL` together to change it).
- *Database start timeout after a forced stop:* start the API again.
