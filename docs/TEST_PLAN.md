# Test plan and results

These are technical tests, not clinical validation.

## Results on 2026-12-26 (Windows 11, Python 3.11, PostgreSQL 16.2, language model off for pytest)

| Suite | Result |
| --- | --- |
| Backend (`pytest`) | 350 passed |
| Browser tests in Edge (`playwright`): journeys, layout, accessibility, languages, accounts, new modules | 28 passed (see [UI_QA](UI_QA.md)) |
| Live Groq, 6 demo questions in English, Hindi and Telugu | 4 answered with a source, 2 declined as intended |

First backend run: 74 passed, 3 failed (US spelling not matched, weaker passage ranked first, prose
read as a laboratory value). The code was fixed and the suite rerun.

## Coverage

| Area | Cases |
| --- | --- |
| Knowledge questions with expected passage | 20 |
| Unsupported questions (must abstain) | 4 |
| Emergency phrases (English, Hindi, Telugu) | 10 |
| Diagnosis/medicine requests | 18 |
| Education questions that must not be refused | 25 |
| Appointments, including a 5-way concurrent booking | 10 |
| Authentication, authorisation, isolation | 13 |
| Report upload, extraction, access | 8 |
| Language model adapter (mocked) | 4 |

The questions were written alongside the demo documents, so they show the pipeline works and are
**not** an accuracy measurement. Measured results on separate cases are in [EVALUATION](report/EVALUATION.md).

## Not yet tested

Translation wording checked by a native reader; prompt-injection resistance against a live model; OCR of scanned
pages (no Tesseract here); Docker deployment; response times under load; voice input; usability with users.
Extraction is tested on 15 synthetic layouts made by this project; no real laboratory's report has been tried.
