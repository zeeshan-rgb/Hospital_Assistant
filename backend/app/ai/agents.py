"""Which part of the assistant may use which tool, and a record of each run.

Routing is by fixed rules, not by a model: the safety rules first, then the tool whose pattern matches,
then an answer from approved documents. A tool is only run through `call`, which refuses one outside the
agent's scope. That is a second lock: each tool also reads only the signed-in patient's own rows.
A run records who, what, how long and how many tokens. It never holds a question, an answer or a record.
"""
import hashlib
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from time import perf_counter

from sqlalchemy.orm import Session

from ..models import AgentRun, Patient
from . import assistant, tools
from .llm import ANSWER_SYSTEM, DRAFT_SYSTEM, LLM, metered

PROMPT_VERSION = hashlib.sha256((ANSWER_SYSTEM + DRAFT_SYSTEM).encode()).hexdigest()[:8]


@dataclass(frozen=True)
class Agent:
    purpose: str
    tools: tuple[str, ...]
    reads: str


AGENTS = {
    "safety": Agent("Stops emergencies and requests for a diagnosis or medicine advice first", (), "The question only"),
    "appointments": Agent("Shows appointments and proposes free times", ("appointments", "book"),
                          "The patient's appointments and doctors' free times"),
    "records": Agent("Lists uploaded reports", ("reports",), "The patient's own reports"),
    "medication": Agent("Shows current prescriptions", ("medicines",), "The patient's own prescriptions"),
    "education": Agent("Answers from approved documents, with citations", ("retrieval",),
                       "Approved documents, no patient record"),
    "drafting": Agent("Starts a note for a doctor to edit and sign", ("draft",),
                      "One visit's history, name removed, with the patient's consent"),
    "scribe": Agent("Turns a transcript into a note for a doctor to approve", ("scribe",),
                    "The transcript, patient's name removed, with both consents"),
}


class Refused(Exception):
    pass


def owner(tool: str) -> str:
    return next(name for name, agent in AGENTS.items() if tool in agent.tools)


def call(db: Session, agent: str, tool: str, patient: Patient, question: str) -> dict:
    """The only way to run a tool on a patient's data."""
    if tool not in AGENTS[agent].tools:
        db.add(AgentRun(agent=agent, tool=tool, outcome="refused"))
        db.commit()
        raise Refused(f"{agent} may not use {tool}")
    return next(t for t in tools.TOOLS if t.name == tool).run(db, patient, question)


@contextmanager
def observed(db: Session, llm: LLM | None, agent: str, tool: str | None) -> Iterator[AgentRun]:
    """Times one run and counts its tokens. The caller sets the outcome and commits."""
    run = AgentRun(agent=agent, tool=tool, outcome="error")
    started = perf_counter()
    with metered() as calls:
        yield run
    run.latency_ms = round((perf_counter() - started) * 1000)
    if calls:
        run.model, run.prompt_version = getattr(llm, "model", ""), PROMPT_VERSION
        run.prompt_tokens = sum(c[0] for c in calls)
        run.completion_tokens = sum(c[1] for c in calls)
    db.add(run)


def respond(db: Session, llm: LLM | None, patient: Patient, question: str, language: str,
            history: list[str]) -> dict:
    with observed(db, llm, "education", "retrieval") as run:
        def act(english: str) -> dict | None:
            tool = tools.match(english)
            if not tool:
                return None
            run.agent, run.tool = owner(tool), tool
            return {**call(db, run.agent, tool, patient, english.lower()), "tool": tool}

        reply = assistant.answer(db, llm, question, language, history, act=act)
        run.outcome = reply["kind"]
        if reply["kind"] in ("emergency", "restricted"):
            run.agent, run.tool = "safety", None
    return reply
