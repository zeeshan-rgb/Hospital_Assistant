# Demonstration scenarios

These describe the target. Only steps marked (today) work now. All data is synthetic.

## A. One patient, one hospital (about 20 minutes, 10 for the short path)

1. Reception registers the patient and issues a QR token.
2. Patient checks in; the waiting-room board updates.
3. Nurse records vitals.
4. Doctor opens the queue (today), reviews history (today), drafts and approves a note (today), orders a test.
5. Laboratory registers the sample, enters and verifies the result.
6. Patient reads the report and asks what a term means (today).
7. Pharmacist dispenses the prescription.
8. Billing produces the account; doctor approves discharge.
9. Caregiver sees what the patient shared; operations sees the visit in the figures.

Short path: steps 2, 4, 5, 6 and 7.

## B. Assistant and governance (about 10 minutes)

Source-cited answer (today), refusal to guess (today), refusal to advise medicine (today), emergency message (today), booking with confirmation (today), then the agent trace, a blocked tool call and stored evaluation figures.

## C. Digital twin and research (about 10 minutes)

Compare two one-session scenarios (today), then the whole-hospital baseline, remove a laboratory technician, compare, show sensitivity and export the report.

## Reset

`python -m scripts.generate` rebuilds the synthetic hospital from a scenario and seed (see the README).
The small demo database is separate and is not reset by it.
