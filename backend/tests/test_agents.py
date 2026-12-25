"""Agents: each tool has one owner, anything else is refused and recorded, and no text is kept."""
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.ai import agents, tools
from app.ai.llm import GroqLLM
from app.models import AgentRun, Patient


def rows(db):
    return db.scalars(select(AgentRun).order_by(AgentRun.id)).all()


def ask(client, text):
    session = client.post("/api/assistant/sessions").json()["id"]
    reply = client.post(f"/api/assistant/sessions/{session}/messages", json={"message": text, "language": "en"})
    assert reply.status_code == 200, reply.text
    return reply.json()


def test_every_tool_has_exactly_one_agent():
    for tool in tools.TOOLS:
        assert [a for a, spec in agents.AGENTS.items() if tool.name in spec.tools] == [agents.owner(tool.name)]


def test_a_tool_outside_an_agents_scope_is_refused_and_recorded(db):
    patient = db.scalars(select(Patient)).first()
    for agent in ("education", "appointments", "safety"):
        with pytest.raises(agents.Refused):
            agents.call(db, agent, "reports", patient, "show my reports")
    assert [(r.agent, r.tool, r.outcome) for r in rows(db)] == [
        ("education", "reports", "refused"), ("appointments", "reports", "refused"), ("safety", "reports", "refused")]
    assert agents.call(db, "records", "reports", patient, "show my reports")["items"] == []


def test_each_question_is_routed_recorded_and_counted_without_its_text(db, patient, admin):
    ask(patient, "show my prescriptions")
    ask(patient, "I have crushing chest pain")
    ask(patient, "What is zzqx?")
    assert [(r.agent, r.outcome) for r in rows(db)] == [
        ("medication", "tool"), ("safety", "emergency"), ("education", "abstain")]
    report = admin.get("/api/admin/governance")
    assert report.status_code == 200
    by_agent = {a["agent"]: a for a in report.json()["agents"]}
    assert by_agent["medication"]["runs"] == 1 and by_agent["drafting"]["runs"] == 0
    assert report.json()["outcomes"] == {"tool": 1, "emergency": 1, "abstain": 1}
    assert any(e["checks"] for e in report.json()["evaluations"])
    assert [r["agent"] for r in report.json()["recent"]] == ["education", "safety", "medication"]
    for secret in ("crushing", "zzqx", "my prescriptions"):
        assert secret not in report.text


def test_tokens_and_model_come_from_the_reply(db):
    llm = GroqLLM("not-a-real-key", "test-model")
    reply = SimpleNamespace(usage=SimpleNamespace(prompt_tokens=30, completion_tokens=12),
                            choices=[SimpleNamespace(finish_reason="stop", message=SimpleNamespace(content="hi"))])
    llm.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: reply)))
    with agents.observed(db, llm, "education", "retrieval") as run:
        llm.to_english("namaste")
        llm.to_english("namaste")
        run.outcome = "answer"
    db.commit()
    saved = rows(db)[0]
    assert (saved.model, saved.prompt_tokens, saved.completion_tokens) == ("test-model", 60, 24)
    assert saved.prompt_version == agents.PROMPT_VERSION
