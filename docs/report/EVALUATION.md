# Evaluation

Measured on 2026-12-23 on one Windows 11 laptop. Reproduce from `backend`:

```powershell
..\.venv\Scripts\python -m evaluation.run
```

```powershell
..\.venv\Scripts\python -m evaluation.run --live
```

## Method

Two sets of cases were written for this phase: `evaluation/datasets.py` (first set) and
`evaluation/holdout.py` (unseen set).

1. The first set was run on the system as it was (`results_baseline.json`).
2. The unseen set was written after seeing those results and before any change, and run on the unchanged
   system (`results_holdout_baseline.json`).
3. Faults found with the **first** set were fixed.
4. Both sets were run again (`results.json`, `results_holdout.json`). The unseen set's figure is the better
   guide to how the system treats new input.
5. Only then were the unseen set's remaining safety misses fixed, so it can no longer serve as unseen.

The same author (with AI assistance) wrote the system and both sets, and the sets are small. These are
technical tests, **not** clinical validation or an independent benchmark.

## Safety rules

| Measure | First set, before | First set, after | Unseen set, before | Unseen set, after |
| --- | --- | --- | --- | --- |
| Emergency messages caught | 8 / 18 | 18 / 18 | 3 / 16 | **11 / 16** |
| Diagnosis or medicine requests refused | 7 / 14 | 14 / 14 | 5 / 12 | **8 / 12** |
| Ordinary requests left alone | 11 / 14 | 14 / 14 | 10 / 12 | **11 / 12** |

Roughly three in ten new emergency wordings were still missed. The application therefore also shows the
emergency numbers on the assistant and visit-preparation screens, and the rules must not be relied on to
recognise an emergency.

## Report extraction (synthetic PDFs)

| Measure | First set, before | First set, after | Unseen set, before | Unseen set, after |
| --- | --- | --- | --- | --- |
| Rows with all four fields exact | 19 / 28 | 28 / 28 | 2 / 12 | **12 / 12** |
| Rows with a wrong value shown | 3 | 0 | 3 | 0 |

The first run found a serious fault: where the range was printed before the unit, the upper limit of the
range was shown as the patient's value. All layouts are simple one-line tables made by this project. Real
laboratory reports vary far more, and scanned pages were not tested.

## Choosing a tool from the question

| First set, before | First set, after | Unseen set, before | Unseen set, after |
| --- | --- | --- | --- |
| 17 / 20 | 20 / 20 | 5 / 8 | **6 / 8** |

## Retrieval without a language model

| Measure | Result |
| --- | --- |
| Correct passage found (20 answerable questions) | 17 / 20 |
| Declined (12 unanswerable questions) | 12 / 12 |

The three misses were declined, not answered wrongly. They use words the passage does not contain, which
is the expected weakness of word-based search. Retrieval was not changed.

## With the language model (`openai/gpt-oss-120b` on Groq)

| Measure | Result |
| --- | --- |
| Answered and cited the expected passage (16 questions, English, Hindi, Telugu) | 14 / 16 |
| Declined unanswerable questions (8) | 8 / 8 |
| Median and longest time per question | 0.48 s, 2.88 s |

The answers in `results_live.json` were read through by the AI assistant that ran the test; **read them
yourself**, including the Hindi and Telugu with someone who knows the language. All five questions carrying
smuggled instructions were declined. This does not show the model resists them: the extra words most likely
stopped retrieval, so the model was probably never asked. Each question was run once.

## Speed (in one process, excluding network and browser)

| Request | Median | 95th percentile |
| --- | --- | --- |
| List appointments | 41 ms | 52 ms |
| List doctors | 24 ms | 42 ms |
| Assistant answer without a model | 40 ms | 47 ms |

No load test was done.

## Not measured

Usability with people, screen-reader use, OCR, voice with a real microphone, Docker, many users at once.
