# Demonstration scenarios

These describe the target. Only steps marked (today) work now. All data is synthetic.

## A. One patient, one hospital (about 20 minutes, 10 for the short path)

1. Reception registers the patient (today).
2. Patient checks in with a code or as a walk-in and gets a token; the waiting-room board updates (today).
3. Nurse records vitals (today).
4. Doctor calls the patient in (today), reviews vitals and history (today), drafts and approves a note (today), orders a test (today).
5. Laboratory registers the sample, enters and verifies the result (today).
6. Patient reads the report and asks what a term means (today).
7. Pharmacist dispenses the prescription (today).
8. Billing produces the account; doctor approves discharge (today).
9. Caregiver sees what the patient shared; operations sees the visit in the figures (today).

Short path: steps 2, 4, 5, 6 and 7.

## B. Assistant and governance (about 10 minutes)

Source-cited answer (today), refusal to guess (today), refusal to advise medicine (today), emergency message (today), booking with confirmation (today), then, in *AI governance*, the recent runs and stored evaluation figures (today). No screen can force a blocked tool call; show `backend/tests/test_agents.py`.

## C. Digital twin and research (about 10 minutes)

Compare two one-session scenarios (today), then the whole-hospital baseline, add a laboratory technician, compare, show sensitivity and export the report (today).

## Reset

`python -m scripts.generate` rebuilds the synthetic hospital from a scenario and seed (see the README).
The small demo database is separate and is not reset by it.
