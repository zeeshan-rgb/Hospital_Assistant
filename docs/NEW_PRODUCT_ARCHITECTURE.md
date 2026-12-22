# Target architecture

The modular monolith stays. New work is added as modules, not services.

```mermaid
flowchart TB
  subgraph Web[Next.js]
    P[Patient hub] --- D[Doctor copilot] --- AD[Intelligence + CareFlow]
  end
  Web --> API[FastAPI: auth, authorization, workflows, audit]
  API --> AI[ai: safety, retrieval, tool registry, drafting]
  API --> DOC[documents: extraction, positions, OCR]
  API --> OPS[operations: analytics queries, simulation engine]
  AI --> DB[(PostgreSQL + pgvector)]
  DOC --> DB
  OPS --> DB
  DOC --> FS[(file storage)]
  AI -.-> LLM[Groq via a provider interface]
```

## Rules

- The model never touches the database. It may only request a registered tool; the tool runs with the
  signed-in user's permissions, validates input and writes an audit event.
- Anything that changes data is prepared by the assistant and executed only after the user confirms.
- AI-written clinical text is a draft until a doctor edits or approves it, and is stored as such.
- The simulation engine is pure, seeded Python: same inputs, same results. A model may only summarise.
- Redis, object storage and a task queue are added only when a measured need appears.

## New data (added by migrations when first used)

`document_extractions`, `tool_events`, `drafts`, `feedback`, `simulation_scenarios`, `simulation_runs`.
