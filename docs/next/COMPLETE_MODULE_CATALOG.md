# Module catalog

**Built** = exists today (see the audit for how well it is tested). **Plan** = to build, in backlog order. **Later** = only if time remains. Effort is relative: S, M, L.

| Module | State | Effort | Note |
| --- | --- | --- | --- |
| Sign-in, sessions, password reset | Built | | |
| Roles for 10 kinds of user | Built | | every role has screens |
| Patient registration, patient number, duplicate check | Built | | |
| QR check-in, queue token | Built | | the desk scans or types the code |
| Self-service kiosk | Later | S | |
| Department and doctor queues, waiting-room board | Built | | polled, no waiting-time estimate |
| Appointments | Built | | |
| Nursing intake, vitals, notes | Built | | |
| Nursing handover | Later | S | |
| Doctor workspace, drafts, approval, orders, referral, discharge summary | Built | | |
| Laboratory orders to verified report | Built | | five demonstration tests |
| Pharmacy stock, batches, dispensing | Built | | |
| Purchase orders, returns | Later | S | |
| Billing, invoices, claim checklist | Built | M | no approval decisions, no real payments |
| Wards, beds, admission, transfer, discharge | Built | M | |
| Caregiver access | Built | M | |
| Document extraction and review | Built | | OCR unverified |
| Document comparison across dates, versions | Plan | M | |
| AI assistant with sources and tools | Built | | |
| Agent registry, traces, orchestrator | Built | M | |
| Semantic retrieval | Built | M | model downloaded once with `scripts.get_model` |
| Consultation scribe from synthetic transcript | Plan | M | |
| Telehealth video | Plan | L | same-network demo |
| Simulated device readings | Plan | M | trends and data gaps only |
| Single-session simulation | Built | | |
| Hospital digital twin, saved experiments | Built | L | |
| AI governance console | Built | M | |
| Research and knowledge center | Plan | M | needs approved sources |
| Operational analytics | Built | | |
| FHIR export, audit log, consent | Built | | |
| Emergency-access simulation, access review | Plan | S | |
| Hindi and Telugu patient portal | Built | | wording unreviewed |
| Synthetic hospital generator, scenario presets, reset | Built | | grows as modules are added |
| Referrals, certificates, incidents, equipment | Later | S each | |
| Operation theatre, blood bank, ambulance, procurement | Later | M each | |
| DICOM viewer, chronic care, trial registry | Later | M each | |

Optional departments are switched by a `FEATURES` setting, checked by the API as well as the menu.
