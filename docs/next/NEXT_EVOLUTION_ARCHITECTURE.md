# Next evolution: architecture

Status: **proposal**. Nothing in this document is built unless the audit says so.

## Principles

1. Keep the modular monolith: Next.js, FastAPI, PostgreSQL with pgvector. No new services.
2. Every new workflow hangs off one record of a hospital visit, so departments share data instead of copying it.
3. Permissions are checked in the backend against the signed-in person. An AI component never widens them.
4. Synthetic data only. No diagnosis, prescribing, dosing, triage or risk scoring.
5. A module exists when it has a screen, an endpoint, stored data, authorization and tests.

## Shape

```
Browser (one web app, a workspace per role)
   |  same-origin /api, httpOnly cookie
FastAPI
   identity and permissions | visits and queues | clinical | laboratory | pharmacy | billing
   documents | knowledge | orchestrator and agents | simulation | governance | notifications
   |
PostgreSQL + pgvector  and  file storage for reports
   |
Optional: hosted language model (Groq), only for drafting and wording
```

## Identity and permissions

Today `users.role` allows patient, doctor or admin, and routes call `require_role`.

Change to:

- Roles: patient, doctor, nurse, receptionist, lab_technician, pharmacist, billing_officer, operations_manager, caregiver, admin.
- One table in code, `permissions.py`, mapping role to named permissions such as `lab.result.verify`. Routes ask for a permission, not a role. One test walks every route against every role.
- Caregiver access is a `care_grants` row (patient, caregiver, scopes, expiry, revoked_at). The role alone gives nothing.
- Staff see a patient only while that patient has an open visit in their department, or through consent. Each read is audited.
- `admin` stays the only platform administrator. A separate "super administrator" is not worth a second tier for one hospital.

## The visit spine

| Table | Purpose |
| --- | --- |
| `visits` | one hospital visit: patient, department, appointment if any, stage, token number |
| `visit_events` | append-only: who moved the visit to which stage, and when |
| `observations` | nurse-recorded vitals and notes, with author and time |
| `lab_orders`, `lab_samples`, `lab_results` | order, sample, result, verification |
| `stock_batches`, `stock_moves`, `dispenses` | pharmacy stock and dispensing against a `prescriptions` row |
| `services`, `invoices`, `invoice_lines` | catalogue and billing |
| `discharges` | doctor-approved summary and follow-up |

Stages: registered, checked in, intake, waiting, consultation, orders, pharmacy, billing, discharged. Allowed moves are one dictionary in the visits service, and each move names the permission it needs.

`visit_events` also feeds operational figures and gives the digital twin measured stage times (from synthetic use, so still not real-world evidence).

Queue order is arrival or appointment time. Any priority is set by a named staff member and recorded; software never computes it.

## Orchestrator and agents

`app/ai/assistant.py` already applies emergency and restriction rules first, then picks a tool by fixed patterns. The evolution formalises that:

- `AgentTask`: typed input, the signed-in user, the patient in scope.
- An agent is a module with a declared list of tools and data scopes. It is not a separate process or model.
- The orchestrator routes by fixed rules, runs at most a set number of steps, and applies a time limit. Agents do not call each other freely.
- Every tool runs through the same permission and consent checks as the ordinary endpoint.
- `agent_runs` stores agent, tool, outcome, latency, model, prompt version and token counts. It stores no question or record text.
- Anything that changes data stays a proposal the person confirms.

Say "scoped agents with a rule-based orchestrator" in the viva. That is accurate and easier to defend than autonomous agents.

## Retrieval

Current retrieval hashes words and characters into 384 numbers. It matches wording, not meaning. Replace `embed()` with a local 384-dimension multilingual model, re-ingest, and publish before and after figures on the same question sets. The model has to be downloaded once; that needs the owner's approval.

## Digital twin

Extend the seeded simulation from one outpatient session to a network of queues (registration, nursing, consultation, laboratory, pharmacy, beds) with shared staff and capacity.

- Engine: a small event loop of our own (`services/twin.py`); it needs no new dependency.
- Scenarios and results are saved, with seed, assumptions and engine version.
- Output: waiting, throughput, queue length, utilization, occupancy, bottleneck, with percentile ranges and a one-at-a-time sensitivity table.
- Every screen and export says "simulated".

## Telehealth

WebRTC between the two browsers, with offer, answer and candidates passed through short-polled endpoints. No video provider and no recording. It is demonstrated on one machine or one network; without a relay server it will not work across restrictive networks. `Permissions-Policy` currently blocks the camera and must change.

## Ambient documentation

Input is a synthetic transcript first; audio later if wanted. Consent is recorded, the draft goes into the existing `consultation_drafts` flow, and only the doctor's approval makes it a record. Audio is not stored.

## Interoperability

Extend the FHIR export as modules add data (Observation, ServiceRequest, DiagnosticReport, Invoice) and check it with a validator before claiming conformance. ABDM is documented only; no connection exists.
