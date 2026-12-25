# Gap analysis: the next-evolution request against the code

| Requested | What exists | Gap |
| --- | --- | --- |
| Ten role workspaces | patient, doctor, admin; database constraint allows only these | role migration, permission table, seven workspaces |
| Registration and front desk | self-registration | staff registration, patient number, duplicates, QR, tokens |
| Patient flow | appointment states booked, completed, cancelled | visits, stages, queues |
| Nursing | none | all |
| Doctor workspace | queue, history, pre-visit summary, drafts, approval, prescriptions | lab orders, referrals, discharge |
| Laboratory | reading uploaded PDF reports | orders, samples, results, verification |
| Pharmacy | prescriptions and reminders | catalogue, stock, dispensing |
| Beds and wards | none | all |
| Billing and insurance | none | all |
| Theatre, ambulance, blood bank, assets, procurement, incidents, referrals | none | all (marked Later) |
| Specialist agents | one assistant with four tools; a separate doctor draft call | registry, scopes, traces |
| Scribe | doctor drafts from the record, not from a transcript | consent, transcript input |
| Document intelligence 2.0 | page positions, highlighting, review, export | history comparison, versions, verified OCR, table layouts |
| Remote monitoring | none | all |
| Telehealth | none; camera blocked by policy | all |
| Digital twin | one outpatient session, two scenarios, not saved | departments, shared resources, saving, sensitivity |
| Governance | answer feedback, offline evaluation scripts | stored runs, traces, latency, cost, console |
| Research center | three demonstration documents | approved sources, search, notes, comparison |
| Caregiver | none | invitations, scopes, expiry |
| Security | consent, audit, rate limits, retention script | emergency access, suspicious-access log, defects in the audit |
| Synthetic data | small fixed seed | generator and presets |

## Parts of the request to change before building

| Request | Why | Do instead |
| --- | --- | --- |
| Emergency department triage flow | autonomous prioritisation is excluded | arrival-order queue; staff record any priority |
| Monitoring notifications | alerting on values is clinical judgement | notify on missing data and device status |
| Claim readiness | must not look like an approval | a checklist of missing documents |
| Waiting-time estimates | no real data behind them | median of recorded stage times, labelled, hidden when too few |
| Model comparison | needs more than one model and costs money per run | compare Groq models already available; owner approves runs |
| Video "provider" | accounts and keys | peer-to-peer WebRTC for the demo |
| 40-50 minute demonstration | examiners rarely give that long | prepare it, and a 10 minute path through it |
