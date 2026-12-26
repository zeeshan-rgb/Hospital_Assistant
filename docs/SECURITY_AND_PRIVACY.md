# Security and privacy

A design reference is India's DPDP framework. **No compliance is claimed.**

## Implemented

- Ten roles. Routes ask for a named permission (`backend/app/permissions.py`), and a test calls every
  route as every role. Staff accounts are created by an administrator, who never sees their password.
  The front desk sees who is expected today, not why. A switched-off department is refused by the API.
- Arrivals: a visit changes stage only along listed moves, each tied to a permission and logged with who and
  when. A nurse sees a patient only while that patient has an open visit today. A correction to vitals is a
  new entry; the old one stays. The waiting-room board carries tokens only. Check-in codes are keyed to the
  appointment and its day, and the desk still has to be signed in to use one.
- A doctor orders tests, referrals and discharge summaries only on their own appointment. Results are withheld
  from patient and doctor until verified. Dispensing needs a prescription and takes stock in one database step.
- A bed holds one patient (a database index). Bill prices come from the server, never from the request. A
  caregiver's grant is checked on every request, so expiry and withdrawal act at once; appointment reasons
  and clinical notes are never shared.
- The search-by-meaning model runs on this machine: no question is sent anywhere to be matched.
- Assistant tools run only through a gateway that checks the agent's scope; agent run records hold no text.
- Scribe needs its own consent, withdrawable; its output is never signed by software. Video visits are limited to
  the appointment's patient and doctor; the server passes connection details only and records no media.
- Each register states who may open, see and move an entry; theatre, ambulance and blood checks are locked
  against two requests at once.
- Argon2 password hashing; HttpOnly, SameSite=Lax session cookie; logout and deactivation revoke sessions.
- The local start takes `SECRET_KEY` from `.env`, or makes a random one for that run, and both servers listen
  on 127.0.0.1 only. To open the app to a network deliberately, change the `start` script in `frontend/package.json`.
- State-changing requests need a custom header (cross-site request forgery defence); no CORS is enabled.
- Role checks on the server; a doctor needs an appointment to see a patient, plus consent to see reports.
- PDF type, size, page and password checks; generated file names; authorised, no-store downloads.
- Rate limits on registration, login, upload and assistant; audit log without clinical content.
- Consent grant and withdrawal, data export (also as a FHIR bundle), account deletion.
- Password change (signs out other sessions) and single-use, 30-minute reset links that an administrator
  issues; the link is audited and the account holder is notified.
- Content-Security-Policy and Permissions-Policy on the web app; uploads must declare their size.
- Old conversations and audit entries can be deleted with `scripts/retention.py`.
- `npm audit` of the web app's runtime packages reported no known vulnerabilities on 2026-12-23.
  Python packages have not been audited.

## Known gaps before any real use

- Any nurse sees every open visit of the day; nurses are not assigned to departments.
- The front desk can search patients by name, phone or number. Searches are audited, but the search text is not kept.
- A patient registered at the desk without an email has a placeholder address and cannot sign in.
- One laboratory technician may both enter and verify a result; no second person is required.
- Laboratory and pharmacy staff see every open order and running prescription, not those of one counter.
- A verified result, a signed discharge summary and a dispensation cannot be corrected in the app.
- Nothing checks a prescription for interactions or allergies, or compares the quantity given with the dose.
- A patient shares with a caregiver by email address, and the app says when no caregiver account has it.
- Any nurse can move any patient; any billing officer sees every recent visit and what was done at it.
- No email verification or multi-factor authentication. Reset relies on an administrator checking who is
  asking; an administrator could use a link to take over a patient or doctor account. A forgotten
  administrator password can only be fixed in the database.
- The content policy still allows inline scripts, so it limits where content loads from, not injected markup.
- Scribe transcripts are stored until discarded; retention does not remove them. With both consents they are sent
  to Groq with the patient's full name removed; other identifying words are not detected.
- Video uses no relay or TURN server; the camera policy allows this site only.
- Register entries cannot be edited or deleted in the app.
- Rate limits are held in one API process's memory.
- Uploaded files and database are not encrypted at rest by the application; TLS must be added in front.
- No malware scanning of uploads; PDFs are parsed in the API process.
- Retention is run by hand and covers conversations and audit entries only. Account deletion removes all
  linked rows; real hospitals must retain some.
- Audit log is an ordinary table, not tamper-evident.
- Groq receives assistant questions and passages; no data processing agreement is in place.
- Voice input uses the browser's speech service (Edge and Chrome send audio to the vendor). It is optional and labelled on screen.
- With a patient's separate "AI-assisted summaries" consent, a doctor can also send that patient's visit
  reason, written summaries, the doctor's own notes and shared report values to Groq. Name, email and
  phone-like numbers are removed first; other identifying free text is not detected. Use synthetic data only.
- AI note drafts are rejected if they contain a number absent from the source. This does not catch every
  wrong statement, so a doctor must review and accept responsibility before saving. Unsigned drafts are
  deleted when the patient withdraws a consent.
- Emergency and restricted-request rules are keyword patterns, not clinician-reviewed; phrasing can slip past.
  On unseen wording they caught 11 of 16 emergencies ([EVALUATION](report/EVALUATION.md)).
