# AI Hospital Assistant: An Intelligent AI-Powered Healthcare Platform

*Product name: MEDINEXUS 360. Academic major project.*

> **To complete before submission:** title page, certificate, declaration and acknowledgement in your
> institution's format; your name, roll number and guide; a literature survey with sources you have read
> yourself; screenshots from your own machine.

## Abstract

This project is a web platform for a small hospital with separate portals for patients, doctors and
administrators. It handles appointments without double booking, reads values from laboratory report PDFs,
supports consultations, and offers an assistant that answers general health questions only from approved
documents, with citations, in English, Hindi and Telugu. Emergency wording and requests for diagnosis or
medicines are caught by fixed rules before any language model is involved. The system is a demonstration
with synthetic data. It is not a medical device and has not been clinically validated.

## 1. Introduction

### 1.1 Problem

Booking, medical reports, consultation notes and health questions are often handled in separate places.
Patients receive reports they cannot easily follow, and general-purpose chat tools may answer medical
questions confidently without showing a source.

### 1.2 Objectives

1. Role-based portals for patient, doctor and administrator.
2. Appointment booking that cannot create overlapping bookings.
3. Extraction of values from report PDFs exactly as printed, for the patient to check.
4. An assistant that cites its source, declines without evidence and does not diagnose or prescribe.
5. Patient control through consent, export and deletion.

### 1.3 Scope

Included: the above, hospital figures and a clinic-flow simulation. Excluded: diagnosis, triage,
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
| Administrator | approve doctors, manage users and departments, figures, simulation, audit log |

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

**Assistant.** Passages are searched by vector similarity and then filtered by how many of the question's
words they contain. The model returns a fixed JSON shape, and an answer is shown only if it cites a
passage that was actually retrieved.

**Consent.** A doctor sees a patient's reports only with an appointment and consent; AI-assisted summaries
need a second, separate consent.

**CareFlow.** A seeded queueing model: booked arrivals with no-shows, random walk-ins, variable
consultation length. The same inputs give the same result.

## 6. Testing

| Suite | Result on 2026-12-23 |
| --- | --- |
| Backend (`pytest`, language model off) | 290 passed |
| Browser tests in Microsoft Edge (journey, layout, accessibility, languages, accounts) | 12 passed |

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

## 8. Security and privacy

See [SECURITY_AND_PRIVACY](../SECURITY_AND_PRIVACY.md). Main controls: Argon2 password hashing, revocable
sessions, role checks on the server, request-forgery protection, content security policy, rate limits,
upload checks, consent, audit log. Main gaps: no multi-factor authentication or email verification, no
encryption at rest, no malware scanning, safety rules not clinician-reviewed.

## 9. Limitations

- The knowledge base is short demonstration text written for this project.
- Search matches words, not meaning.
- Safety rules miss wording they do not list.
- Hindi and Telugu wording has not been checked by a native speaker.
- Voice was not tried with a real microphone; OCR and Docker deployment were not verified.
- No usability study and no load test.

## 10. Future work

Licensed, clinician-reviewed sources; semantic embeddings; clinical review of safety rules; more report
layouts and OCR testing; ABDM and hospital-system integration; email verification and multi-factor
sign-in; encryption at rest.

## 11. Conclusion

The project shows that booking, records, consultation support and a source-bound health assistant can work
together in one system with server-enforced permissions. Its evaluation also shows where it falls short:
rule-based safety depends on the wording it anticipates, and word-based search declines some questions it
could answer. It is a sound base for study and not a system for clinical use.

## References

1. P. Lewis et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", NeurIPS, 2020.
2. HL7, *FHIR Release 4*, hl7.org/fhir/R4.
3. Government of India, *The Digital Personal Data Protection Act, 2023*.
4. A. Biryukov et al., *Argon2 Memory-Hard Function*, RFC 9106, 2021.
5. M. Jones et al., *JSON Web Token (JWT)*, RFC 7519, 2015.
6. W3C, *Web Content Accessibility Guidelines (WCAG) 2.1*.

*Check each reference against the original before submitting.*
