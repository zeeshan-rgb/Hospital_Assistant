# AI Hospital Assistant: An Intelligent AI-Powered Healthcare Platform

*Product name: MEDINEXUS 360. Academic major project.*

> **To complete before submission:** title page, certificate, declaration and acknowledgement in your
> institution's format; your name, roll number and guide; a literature survey with sources you have read
> yourself; screenshots from your own machine.

## Abstract

This project is a web platform for a small hospital with separate portals for ten roles, from patient and
doctor to reception, nursing, laboratory, pharmacy, billing and caregiver. It follows one visit from arrival
to bill, handles appointments without double booking, reads values from laboratory report PDFs, supports
consultations and video visits, runs a simulated copy of the hospital for experiments, and offers an assistant that answers general health questions only from approved
documents, with citations, in English, Hindi and Telugu. Emergency wording and requests for diagnosis or
medicines are caught by fixed rules before any language model is involved. The system is a demonstration
with synthetic data. It is not a medical device and has not been clinically validated.

## 1. Introduction

### 1.1 Problem

Booking, medical reports, consultation notes and health questions are often handled in separate places.
Patients receive reports they cannot easily follow, and general-purpose chat tools may answer medical
questions confidently without showing a source.

### 1.2 Objectives

1. Role-based portals for every person involved in a visit, with permissions enforced by the server.
2. Appointment booking that cannot create overlapping bookings.
3. Extraction of values from report PDFs exactly as printed, for the patient to check.
4. An assistant that cites its source, declines without evidence and does not diagnose or prescribe.
5. Patient control through consent, export and deletion.

### 1.3 Scope

Included: the above; reception and queues, nursing intake, doctor orders, laboratory, pharmacy, wards, billing
and caregiver access; hospital figures, a clinic-flow simulation and a digital twin; scoped assistant agents
with a governance screen; transcript-to-note drafting; report comparison; an approved-source research library;
video visits; simulated bedside monitors; a teaching image viewer; and registers for theatre, blood,
ambulance, incidents, equipment, purchasing, certificates and follow-up. Excluded: diagnosis, triage,
prescribing by software, payments, integration with any real hospital or government system.

## 2. Related work and technology

- Retrieval-augmented generation (Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive
  NLP Tasks", NeurIPS 2020) is the basis of the assistant: retrieve first, then generate.
- HL7 FHIR R4 is the standard used for the health-data export (hl7.org/fhir/R4).
- India's Digital Personal Data Protection Act, 2023 is used as a design reference for consent and data
  rights. No compliance is claimed.
- W3C Web Content Accessibility Guidelines guide the accessibility checks.

*Add your own survey of comparable hospital systems and health chatbots here.*

## 3. Requirements

### 3.1 Functional

| Role | Requirements |
| --- | --- |
| Patient | register, book and cancel, upload and check reports, ask questions, prepare for visits, consent, export, delete |
| Doctor | set availability, see own patients, pre-visit summary, record consultation and prescriptions |
| Reception, nursing | register and check in, tokens and queue, intake and vitals, ward moves, handover |
| Laboratory, pharmacy, billing | sample to verified result, stock and dispensing, bill from visit events |
| Caregiver | see only what a patient has shared, until it expires or is withdrawn |
| Operations manager | figures, simulation and digital twin, without patient names |
| Administrator | approve doctors, manage users, departments and appointments, figures, AI governance, library, audit log |

Status of each requirement: [REQUIREMENTS_TRACEABILITY](../REQUIREMENTS_TRACEABILITY.md).

### 3.2 Non-functional

Security (hashed passwords, server-side authorisation, audit), privacy (consent, synthetic data),
accessibility, use on phone and desktop, and working without a language model key.

### 3.3 Hardware and software

A computer with 8 GB RAM is a reasonable minimum (not measured). Python 3.11, Node 20 or newer,
PostgreSQL 16 with pgvector, a current browser. A Groq key is optional.

### 3.4 Feasibility

*Technical:* built from open-source components. *Economic:* no licence cost; the model is used through
Groq, whose free allowance and prices should be checked at the time of use. *Operational:* real use would
need clinically approved content, legal review and hospital integration, none of which exist here.

## 4. System design

### 4.1 Architecture

A modular monolith: one web application and one API.

![Architecture](diagrams/architecture.png)

### 4.2 Data flow diagrams

![Context diagram, level 0](diagrams/dfd0.png)

![Level 1](diagrams/dfd1.png)

### 4.3 Use cases

![Use cases](diagrams/usecase.png)

### 4.4 Classes and data model

![Main classes](diagrams/classes.png)

Other tables hold departments, reminders, consents, handovers, drafts, knowledge documents and chunks,
notifications and the audit log.

### 4.5 Sequence: booking

![Booking sequence](diagrams/booking.png)

### 4.6 Activity: answering a question

![Assistant activity](diagrams/assistant.png)

## 5. Implementation

| Layer | Technology |
| --- | --- |
| Web | Next.js, React, TypeScript, Tailwind CSS |
| API | FastAPI, Pydantic |
| Data | PostgreSQL, pgvector, SQLAlchemy, Alembic |
| Reports | PyMuPDF, optional Tesseract OCR |
| Model | Groq, `openai/gpt-oss-120b`, optional |
| Tests | pytest, Playwright, axe-core |

**Appointments.** Free times come from the doctor's weekly hours minus existing bookings. Database
exclusion constraints reject overlaps even when two requests arrive together.

**Report extraction.** Words are regrouped into visual rows; a row is accepted only with a printed range,
a laboratory unit, or a positive/negative result. Values are copied, never judged, and each keeps its
position on the page for highlighting.

**Assistant.** A passage is used if it shares enough of the question's words, or is close enough in meaning
according to a multilingual embedding model that runs on the same computer (`paraphrase-multilingual-MiniLM-L12-v2`,
Apache-2.0). Without that model, matching is by words only. The language model returns a fixed JSON shape, and an answer is shown only if it cites a
passage that was actually retrieved.

**Consent.** A doctor sees a patient's reports only with an appointment and consent; AI-assisted summaries
need a second, separate consent.

**Hospital journey.** A visit moves through fixed stages and an illegal move is refused. A patient sees only
verified laboratory results; dispensing is refused from expired or insufficient stock; a database constraint
stops two patients holding one bed; bills are totalled by the server from recorded events.

**Agents.** Fixed rules choose an agent; each may use only its own tools, and a call outside them is refused and
recorded. The governance screen shows counts, timings and tokens, never question or record text.

**Scribe.** With the patient's consent, a transcript is sorted into a note, or drafted by the model and checked
for numbers that were never said. The doctor edits and approves it into an unsigned draft; signing is separate.

**Video visits.** The server passes connection details between the two browsers; picture and sound go directly
between them and are not recorded. No relay server is used, so it works on one machine or network only.

**Registers.** One engine holds the smaller records, each with its own fields, roles, allowed steps and rules,
for example no overlapping theatre bookings and blood issued only from unexpired units of the identical group.

**Digital twin.** A seeded event-driven model of patients moving through reception, nursing, doctors and other
desks, written for this project. Assumptions are saved with every run, so a run can be repeated exactly.

**CareFlow.** A seeded queueing model: booked arrivals with no-shows, random walk-ins, variable
consultation length. The same inputs give the same result.

## 6. Testing

| Suite | Result on 2026-12-26 |
| --- | --- |
| Backend (`pytest`, language model off) | 350 passed |
| Browser tests in Microsoft Edge (journeys, layout, accessibility, languages, accounts, new modules) | 28 passed |

Details: [TEST_PLAN](../TEST_PLAN.md), [UI_QA](../UI_QA.md).

## 7. Evaluation

The method and every figure are in [EVALUATION](EVALUATION.md).

| Measure, on cases not used for fixing | Before fixes | After fixes |
| --- | --- | --- |
| Emergency messages caught | 3 / 16 | 11 / 16 |
| Diagnosis or medicine requests refused | 5 / 12 | 8 / 12 |
| Report rows read exactly | 2 / 12 | 12 / 12 |
| Correct tool chosen | 5 / 8 | 6 / 8 |

With the language model, 14 of 16 answerable questions cited the expected passage and all 8 unanswerable
questions were declined.

**Search by meaning** (correct passage first; `backend/evaluation/results_retrieval.json`):

| Questions | Words only | Words and meaning |
| --- | --- | --- |
| Used to choose the threshold (26) | 19 | 23 |
| New, reworded (22) | 2 | 11 |

All 14 unanswerable questions were declined in each set, in both modes. The sets are small and written for this
project, so this is a comparison between two methods, not an accuracy rate.

## 8. Security and privacy

See [SECURITY_AND_PRIVACY](../SECURITY_AND_PRIVACY.md). Main controls: Argon2 password hashing, revocable
sessions, role checks on the server, request-forgery protection, content security policy, rate limits,
upload checks, consent, audit log. Main gaps: no multi-factor authentication or email verification, no
encryption at rest, no malware scanning, safety rules not clinician-reviewed.

## 9. Limitations

- The knowledge base is short demonstration text written for this project.
- Half of the reworded test questions are still missed.
- Monitors are simulated; the image viewer reads only uncompressed greyscale files and is not for diagnosis.
- Video visits have no relay server, and notifications stay inside the application (no e-mail or SMS).
- Billing has no tax, discount or refund. The FHIR export has not been checked with a validator.
- Only the patient portal is translated.
- Safety rules miss wording they do not list.
- Hindi and Telugu wording has not been checked by a native speaker.
- Voice was not tried with a real microphone; OCR and Docker deployment were not verified.
- No usability study and no load test.

## 10. Future work

Licensed, clinician-reviewed sources; a better embedding model measured on more questions; clinical review of
safety rules; a relay server for video; real device feeds; more report layouts and OCR testing; ABDM and hospital-system integration; email verification and multi-factor
sign-in; encryption at rest.

## 11. Conclusion

The project shows that booking, records, consultation support and a source-bound health assistant can work
together in one system with server-enforced permissions. Its evaluation also shows where it falls short:
rule-based safety depends on the wording it anticipates, and word-based search declines some questions it
could answer, and even with search by meaning many reworded ones are missed. It is a sound base for study and not a system for clinical use.

## References

1. P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", NeurIPS, 2020.
2. HL7, *FHIR Release 4*, hl7.org/fhir/R4.
3. Government of India, *The Digital Personal Data Protection Act, 2023*.
4. A. Biryukov et al., *Argon2 Memory-Hard Function*, RFC 9106, 2021.
5. M. Jones et al., *JSON Web Token (JWT)*, RFC 7519, 2015.
6. W3C, *Web Content Accessibility Guidelines (WCAG) 2.1*.

*Check each reference against the original before submitting.*
