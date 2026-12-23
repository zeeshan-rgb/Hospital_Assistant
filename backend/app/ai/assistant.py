from collections.abc import Callable

from sqlalchemy.orm import Session

from . import safety
from .llm import LLM, LLMError
from .retrieval import Passage, retrieve


def _reply(kind: str, language: str, text: str | None = None, references: list | None = None, **extra) -> dict:
    return {"kind": kind, "answer": text or safety.MESSAGES[kind][language], "references": references or [],
            "notice": safety.MESSAGES["notice"][language], **extra}


def _extractive(passages: list[Passage], language: str) -> dict:
    """No model configured: quote the best passage verbatim. The text stays in its source language."""
    lead = {"en": "From the approved documents:", "hi": "स्वीकृत दस्तावेज़ों से (मूल अंग्रेज़ी पाठ):",
            "te": "ఆమోదించిన పత్రాల నుండి (అసలు ఆంగ్ల పాఠం):"}[language]
    best = passages[0]
    return _reply("answer", language, f"{lead}\n\n{best.text}", [best.reference()], mode="extractive")


def answer(db: Session, llm: LLM | None, question: str, language: str, history: list[str],
           act: Callable[[str], dict | None] | None = None) -> dict:
    # Order matters: emergencies and restricted requests never reach retrieval or a model.
    if safety.is_emergency(question):
        return _reply("emergency", language)
    if safety.is_restricted(question):
        return _reply("restricted", language)

    query = question
    if llm and not question.isascii():
        try:
            query = llm.to_english(question)
        except LLMError:
            pass
        if safety.is_emergency(query):
            return _reply("emergency", language)
        if safety.is_restricted(query):
            return _reply("restricted", language)

    if act and (done := act(query)):  # the patient's own data; never sent to a model
        return _reply("tool", language, done.pop("text"), notice=safety.MESSAGES["records"][language], **done)

    passages = retrieve(db, query)
    if not passages and history:  # a follow-up such as "and how is it measured?"
        passages = retrieve(db, f"{history[-1]} {query}")
    if not passages:
        return _reply("abstain", language)
    if not llm:
        return _extractive(passages, language)
    try:
        result = llm.answer(question, passages, history[-3:], language)
    except LLMError:
        return _extractive(passages, language)
    by_id = {p.chunk_id: p for p in passages}
    cited = [by_id[i] for i in dict.fromkeys(result.get("cited", [])) if i in by_id]
    if not result.get("supported") or not cited:  # an answer without a real citation is not shown
        return _reply("abstain", language)
    return _reply("answer", language, result["answer"], [p.reference() for p in cited], mode="generated")
