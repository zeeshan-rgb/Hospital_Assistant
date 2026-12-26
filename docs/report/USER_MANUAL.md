# User manual

MEDINEXUS 360 is a demonstration system. It does not diagnose, triage or prescribe. Use invented data
only. **In an emergency call 112 or 108.**

Installing and starting the system is described in the [README](../../README.md). Then open
http://localhost:3000. Demo accounts are listed in the README.

## Staff and caregivers

| Role | Screens |
| --- | --- |
| Receptionist | *Today* (check in), *Register and walk-in*, *Waiting room*, *Registers* (ambulance, follow-up) |
| Nurse | *Intake*, *Wards* (move patients, simulated monitors), *Waiting room*, *Registers* (handover, theatre) |
| Laboratory | *Laboratory*: collect, enter, verify. *Registers*: blood units and requests |
| Pharmacist | *Pharmacy*: stock and dispensing. *Registers*: returns and purchase orders |
| Billing officer | *Billing*: make, issue and mark bills paid |
| Caregiver | *Family care*: only what the patient shared |
| Operations manager | *Intelligence Center*, *CareFlow Lab*, *Digital twin*, *Registers* |

## Video visits and other tools

| Task | How |
| --- | --- |
| Video visit | Both open the booked appointment: *Video visit* (patient) or *Video* (doctor), agree, *Join the visit*. |
| Transcribe a visit | Patient: *Profile & privacy*, *Allow transcription*. Doctor: Consultation tab, *Scribe*. |
| Compare reports | Patient: *Compare reports*. Doctor: the patient's *Reports* tab. |
| Research library | Administrator adds and approves a source; doctors search it. |
| Image viewer | Doctor: *Image viewer*, open an uncompressed DICOM file or the drawn sample. |

## All users

| Task | How |
| --- | --- |
| Create an account | *Register*, choose patient or doctor. A doctor waits for an administrator's approval. |
| Sign in or out | *Sign in*; sign out from the round account button at the top right. |
| Change password | Account button, *Change password*. |
| Forgotten password | Ask the administrator for a reset link. It works once, for 30 minutes. |
| Search for a page | *Search* at the top, or Ctrl+K. |
| Light or dark screen | Moon or sun button at the top. |

## Patient

| Task | How |
| --- | --- |
| Language | Choose English, हिन्दी or తెలుగు at the top. Some text stays in English. |
| Book | *Appointments*: pick a doctor and date, pick a free time, confirm. |
| Cancel or move | *Appointments*, in *Your appointments*. |
| Upload a report | *Document Lab*, choose a PDF (10 MB, 30 pages at most). |
| Check a report | Open it. Click a value to see it on the page, then mark *Matches the original*, *Does not match*, or save a correction. |
| Ask a question | *Care Concierge*. Answers show their source. It declines when the approved documents do not cover the question. |
| Speak a question | *Speak*, then check the text and press *Send*. Your browser's speech service may receive the audio. |
| Prepare for a visit | *Visit preparation*: write what the doctor should know and send it. |
| See history | *Health timeline*. |
| Let a doctor read reports | *Profile & privacy*, *Allow access to reports*. *Withdraw* at any time. |
| Take or remove your data | *Profile & privacy*: *Download my data*, *Download in FHIR format*, *Delete my account*. |

## Doctor

| Task | How |
| --- | --- |
| Today's work | The first screen lists today, visits awaiting a note, and what comes next. |
| Set hours | *Schedule & profile*, *Weekly availability*. |
| Prepare | Open a patient from the queue: the pre-visit summary shows the reason for the visit, what the patient wrote, earlier consultations and current medicines. |
| Record a visit | In the consultation tab write *Clinical notes* (doctors only) and a *Summary for the patient*, then *Approve and save*. *Save draft* keeps unfinished work. |
| AI draft | Available only if the patient allowed AI-assisted summaries. Read and correct it; you are responsible for what is saved. |

## Administrator

| Task | How |
| --- | --- |
| Approve a doctor | *Users*, check the registration number with the medical council, then *Approve*. |
| Deactivate or reset | *Users*, *Deactivate* or *Reset password*. |
| Departments | *Departments*: add, edit, or remove an unused one. |
| Cancel a booking | *Appointments*. |
| AI use | *AI governance*. |
| Figures | *Intelligence Center*: choose dates and department; export as CSV. |
| Try a clinic setup | *CareFlow Lab*: set two scenarios and compare. It is a model, not a forecast. |
| Who did what | *Audit log*. |

## If something goes wrong

| Message | Meaning |
| --- | --- |
| That time is not available | Someone else booked it. Choose another. |
| Too many requests | Wait a few minutes. |
| Could not read scanned page | The PDF is an image and OCR is not installed. |
| Microphone access is blocked | Allow the microphone for this site in the browser. |
