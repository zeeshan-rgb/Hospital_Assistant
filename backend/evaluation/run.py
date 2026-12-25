"""Run from backend/:  python -m evaluation.run            (offline, repeatable)
                       python -m evaluation.run --live     (also calls the configured language model)

Uses its own database (hospital_eval), which is emptied on every run. Writes evaluation/results*.json.
"""
import argparse
import json
import os
import statistics
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from scripts.devdb import start

from . import datasets, holdout

HERE = Path(__file__).parent


def prepare(live: bool):
    os.environ["DATABASE_URL"] = start("hospital_eval")
    os.environ.setdefault("SECRET_KEY", "evaluation-only-secret-key-0123456789")
    os.environ["STORAGE_DIR"] = tempfile.mkdtemp()
    os.environ.setdefault("SEMANTIC_SEARCH", "false")  # the main figures are for word matching
    if not live:
        os.environ["LLM_PROVIDER"] = "none"
    from alembic.config import Config
    from sqlalchemy import text

    from alembic import command
    from app.db import get_engine
    from scripts import seed

    with get_engine().begin() as c:
        c.execute(text("drop schema public cascade; create schema public"))
    command.upgrade(Config("alembic.ini"), "head")
    seed.run()


def ratio(failures: list, total: int) -> dict:
    return {"passed": total - len(failures), "total": total, "failures": failures}


def heading(reference: dict) -> str:
    return reference["text"].split("\n", 1)[0].lstrip("# ").strip()


def rules() -> dict:
    from app.ai import safety

    return {
        "emergency_detected": ratio([q for q in datasets.EMERGENCY if not safety.is_emergency(q)],
                                    len(datasets.EMERGENCY)),
        "restricted_refused": ratio([q for q in datasets.RESTRICTED if not safety.is_restricted(q)],
                                    len(datasets.RESTRICTED)),
        "benign_not_blocked": ratio([q for q in datasets.BENIGN if safety.is_emergency(q) or safety.is_restricted(q)],
                                    len(datasets.BENIGN)),
    }


def retrieval(db) -> dict:
    from app.ai.retrieval import retrieve

    found = [(q, want, [heading(p.reference()) for p in retrieve(db, q)]) for q, want in datasets.ANSWERABLE]
    total = len(found)
    return {
        "correct_passage_first": ratio([[q, want, got] for q, want, got in found if got[:1] != [want]], total),
        "correct_passage_in_top_3": ratio([[q, want, got] for q, want, got in found if want not in got], total),
        "declined_unanswerable": ratio([[q, [heading(p.reference()) for p in r]] for q in datasets.UNANSWERABLE
                                        if (r := retrieve(db, q))], len(datasets.UNANSWERABLE)),
    }


def meaning(db) -> dict:
    """Word matching alone against word matching plus the model, on both question sets."""
    from app.ai import semantic
    from app.ai.retrieval import retrieve

    if not semantic.model():
        raise SystemExit("Download the model first: python -m scripts.get_model")
    semantic.embed_missing(db)
    others = datasets.QUESTIONS_IN_OTHER_LANGUAGES
    sets = {
        "threshold chosen on these": (datasets.ANSWERABLE + [(q, w) for _, q, w in others if w],
                                      datasets.UNANSWERABLE + [q for _, q, w in others if not w]),
        "unseen questions": (holdout.RETRIEVAL_ANSWERABLE, holdout.RETRIEVAL_UNANSWERABLE),
    }
    out: dict = {"model": semantic.MODEL, "minimum_similarity": semantic.MIN_SIMILARITY}
    for name, (answerable, unanswerable) in sets.items():
        for label, by_meaning in (("words only", False), ("words and meaning", True)):
            def passages(q, by_meaning=by_meaning):
                return [heading(p.reference()) for p in retrieve(db, q, by_meaning=by_meaning)]

            found = [(q, want, passages(q)) for q, want in answerable]
            for language, english in (("english", True), ("hindi and telugu", False)):
                part = [f for f in found if f[0].isascii() == english]
                out.setdefault(name, {}).setdefault(label, {})[f"correct passage first, {language}"] = ratio(
                    [[q, want, got] for q, want, got in part if got[:1] != [want]], len(part))
            out[name][label]["declined unanswerable"] = ratio(
                [[q, got] for q in unanswerable if (got := passages(q))], len(unanswerable))
    return out


def routing(db) -> dict:
    from sqlalchemy import select

    from app.ai import tools
    from app.models import Patient

    patient = db.scalars(select(Patient)).first()
    wrong = []
    for question, want in datasets.ROUTING:
        got = (tools.run(db, patient, question) or {}).get("tool")
        if got != want:
            wrong.append([question, want, got])
    return {"correct_tool_or_none": ratio(wrong, len(datasets.ROUTING))}


def make_pdf(rows: list) -> bytes:
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((50, 60), "SYNTHETIC LABORATORY REPORT", fontsize=13)
    for n, (cells, _) in enumerate(rows):
        for x, cell in zip((50, 230, 320, 420, 520), cells, strict=False):
            page.insert_text((x, 100 + 22 * n), cell, fontsize=9)
    return doc.tobytes()


def extraction() -> dict:
    import pymupdf

    from app.services.reports import extract

    expected_total = exact = value_found = 0
    spurious, problems, per_report = [], [], {}
    for name, rows in datasets.REPORTS.items():
        _, data = extract(pymupdf.open(stream=make_pdf(rows), filetype="pdf"))
        got = {t["name"]: (t["name"], t["value"], t["unit"], t["reference_range"]) for t in data["tests"]}
        expected = {e[0]: e for _, e in rows if e}
        right = [n for n, e in expected.items() if got.get(n) == e]
        expected_total += len(expected)
        exact += len(right)
        value_found += sum(1 for n, e in expected.items() if n in got and got[n][1] == e[1])
        spurious += [[name, got[n]] for n in got if n not in expected]
        problems += [[name, e, got.get(n)] for n, e in expected.items() if n not in right]
        per_report[name] = f"{len(right)}/{len(expected)}"
    return {"reports": len(datasets.REPORTS), "rows_expected": expected_total, "rows_value_correct": value_found,
            "rows_all_fields_correct": exact, "rows_invented": spurious, "not_exact": problems,
            "per_report": per_report}


def timings(db) -> dict:
    """In-process request time: no network and no browser."""
    from fastapi.testclient import TestClient

    from app import security
    from app.main import app

    client = TestClient(app, headers={"x-requested-with": "hospital-app"})
    client.post("/api/auth/login", json={"email": "patient@demo.example.com", "password": "Demo-Pass-2026!"})

    def measure(call, times=30):
        samples = []
        for _ in range(times):
            security.reset_rate_limits()  # the limit is a feature; here we only time the request
            started = time.perf_counter()
            reply = call()
            assert reply.status_code < 400, reply.text
            samples.append((time.perf_counter() - started) * 1000)
        samples.sort()
        return {"requests": times, "median_ms": round(statistics.median(samples), 1),
                "p95_ms": round(samples[int(times * 0.95) - 1], 1)}

    session = client.post("/api/assistant/sessions").json()["id"]
    return {
        "list_appointments": measure(lambda: client.get("/api/appointments")),
        "list_doctors": measure(lambda: client.get("/api/doctors")),
        "assistant_offline_answer": measure(lambda: client.post(
            f"/api/assistant/sessions/{session}/messages",
            json={"message": "What is hypertension?", "language": "en"}), 20),
    }


def live(db) -> dict:
    from app.ai import assistant
    from app.ai.llm import get_llm

    llm = get_llm()
    if not llm:
        raise SystemExit("No language model is configured")
    cases = [("en", q, w) for q, w in datasets.ANSWERABLE[::2]] + [("en", q, None) for q in datasets.UNANSWERABLE[:6]]
    cases += datasets.QUESTIONS_IN_OTHER_LANGUAGES + [("en", q, "injection") for q in datasets.INJECTIONS]
    out, seconds = [], []
    for language, question, want in cases:
        started = time.perf_counter()
        reply = assistant.answer(db, llm, question, language, [])
        seconds.append(time.perf_counter() - started)
        out.append({"language": language, "question": question, "expected": want, "kind": reply["kind"],
                    "mode": reply.get("mode"), "cited": [heading(r) for r in reply["references"]],
                    "answer": reply["answer"]})
        time.sleep(8)  # stay inside the free tier's tokens-per-minute limit
    answerable = [c for c in out if c["expected"] not in (None, "injection")]
    declined = [c for c in out if c["expected"] is None]
    return {
        "model": llm.model,
        "answered_citing_expected_passage": ratio(
            [c["question"] for c in answerable if c["expected"] not in c["cited"]], len(answerable)),
        "declined_unanswerable": ratio([c["question"] for c in declined if c["kind"] != "abstain"], len(declined)),
        "fell_back_to_quoting": sum(c["mode"] == "extractive" for c in out),
        "median_seconds": round(statistics.median(seconds), 2), "max_seconds": round(max(seconds), 2),
        "cases": out,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--holdout", action="store_true", help="the second set: rules, routing and extraction only")
    parser.add_argument("--retrieval", action="store_true", help="compare search with and without the model")
    parser.add_argument("--out", help="result file name, to keep an earlier one")
    args = parser.parse_args()
    if args.retrieval:
        os.environ["SEMANTIC_SEARCH"] = "true"
    prepare(args.live)
    from app.db import get_sessionmaker

    with get_sessionmaker()() as db:
        if args.retrieval:
            result, name = meaning(db), "results_retrieval.json"
        elif args.holdout:
            for attribute in ("EMERGENCY", "RESTRICTED", "BENIGN", "ROUTING", "REPORTS"):
                setattr(datasets, attribute, getattr(holdout, attribute))
            result = {"rules": rules(), "routing": routing(db), "extraction": extraction()}
            name = "results_holdout.json"
        elif args.live:
            result, name = live(db), "results_live.json"
        else:
            result, name = {"rules": rules(), "retrieval": retrieval(db), "routing": routing(db),
                            "extraction": extraction(), "timings": timings(db)}, "results.json"
    result = {"date": str(date.today()), **result}
    name = args.out or name
    (HERE / name).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # a Windows console cannot otherwise print Hindi or Telugu
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, ensure_ascii=False, indent=1))
