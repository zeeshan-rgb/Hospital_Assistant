# Roadmap for the next evolution

Each stage ends with all tests passing, documents updated, a commit and the owner's review. The application stays usable after every stage.

| Stage | Backlog | Outcome | Request phases |
| --- | --- | --- | --- |
| 0 | audit and design | done | 0, 1 |
| 1 | A1-A3 | **done**: roles and synthetic hospital | 3 |
| 2 | B1-B4 | **done**: a patient can arrive, check in and be seen by a nurse | 4, 6 |
| 3 | B5-B7 | **done**: orders, laboratory and pharmacy | 5, 7, 8 |
| 4 | B8-B11 | **done**: beds, billing, caregivers, full journey | 9, 10 |
| 5 | D1-D2 | **done**: hospital digital twin | 15 |
| 6 | C1-C3 | **done**: agents, retrieval and governance | 13, 16 |
| 7 | C4-C5, D3-D5, E | **done**: scribe, comparison, research, video visits, devices, registers | 11, 12, 14 |
| 8 | evaluation, security, report | documents updated; Docker, OCR and native-speaker review still open | 17-19 |

The existing design system covers phase 2; new screens reuse it.

The digital twin is placed before the agent work because it depends only on stages 1-4 and is the most distinctive feature. If time runs short, stop after stage 6: that is a complete project.
