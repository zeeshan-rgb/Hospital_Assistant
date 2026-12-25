"""Figures for the governance screen, all from stored rows and stored evaluation files."""
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import median

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai.agents import AGENTS, PROMPT_VERSION
from ..models import AgentRun, now
from .analytics import assistant_use

EVALUATION = Path(__file__).parents[2] / "evaluation"


def scores(node: object, name: str = "") -> list[dict]:
    if not isinstance(node, dict):
        return []
    if isinstance(node.get("passed"), int) and isinstance(node.get("total"), int):
        return [{"check": name, "passed": node["passed"], "total": node["total"]}]
    return [found for key, value in node.items() for found in scores(value, f"{name} {key}".strip().replace("_", " "))]


def evaluations() -> list[dict]:
    """Passed out of total for every check in every stored result file. The questions are left out."""
    out = []
    for path in sorted(EVALUATION.glob("results*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        out.append({"file": path.name, "date": data.get("date"), "checks": scores(data)})
    return out


def report(db: Session, days: int = 30) -> dict:
    runs = db.scalars(select(AgentRun).where(AgentRun.created_at >= now() - timedelta(days=days))).all()
    agents = []
    for name, agent in AGENTS.items():
        mine = [r for r in runs if r.agent == name]
        times = sorted(r.latency_ms for r in mine if r.outcome != "refused")
        agents.append({
            "agent": name, "purpose": agent.purpose, "tools": list(agent.tools), "reads": agent.reads,
            "runs": len(times), "refused": sum(r.outcome == "refused" for r in mine),
            "errors": sum(r.outcome == "error" for r in mine),
            "median_ms": round(median(times)) if times else None,
            "p95_ms": times[int(0.95 * (len(times) - 1) + 0.5)] if times else None,
            "tokens": sum(r.prompt_tokens + r.completion_tokens for r in mine),
        })
    today = date.today()
    return {
        "days": days, "agents": agents, "outcomes": dict(Counter(r.outcome for r in runs)),
        "models": dict(Counter(r.model for r in runs if r.model)), "prompt_version": PROMPT_VERSION,
        "recent": [{"id": r.id, "at": r.created_at, "agent": r.agent, "tool": r.tool, "outcome": r.outcome,
                    "ms": r.latency_ms} for r in sorted(runs, key=lambda r: -r.id)[:20]],
        "replies": assistant_use(db, today - timedelta(days=days - 1), today),
        "evaluations": evaluations(),
    }
