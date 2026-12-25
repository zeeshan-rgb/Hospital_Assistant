"""Search by meaning: it adds to word matching, is off without the model, and never explains a test name."""
import pytest
from sqlalchemy import select

from app.ai import semantic
from app.ai.retrieval import retrieve
from app.config import get_settings
from app.models import EMBEDDING_DIM, KnowledgeChunk

QUESTION = "zzqx flarn"  # shares no word with any document


def unit(position):
    return [1.0 if i == position else 0.0 for i in range(EMBEDDING_DIM)]


@pytest.fixture
def stand_in(db, monkeypatch):
    """Vectors chosen by hand: the question means the same as the Creatinine passage and nothing else."""
    for row in db.scalars(select(KnowledgeChunk)).unique():
        row.semantic = unit(0 if row.content.startswith("Creatinine") else 1)
    db.commit()
    monkeypatch.setattr(semantic, "embed", lambda text: unit(0) if text == QUESTION else unit(2))


def test_a_passage_close_in_meaning_is_found(db, stand_in):
    found = retrieve(db, QUESTION)
    assert [p.text.split("\n")[0] for p in found] == ["Creatinine"]
    assert retrieve(db, QUESTION, by_meaning=False) == []


def test_word_matching_still_works_beside_it(db, stand_in):
    assert retrieve(db, "What is hypertension?")[0].text.startswith("Hypertension")


def test_without_the_model_nothing_is_downloaded_and_words_still_match(db, monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "semantic_search", True)
    monkeypatch.setattr(get_settings(), "model_dir", tmp_path)
    semantic.model.cache_clear()
    try:
        assert semantic.embed("anything") is None
        assert not list(tmp_path.rglob("*.onnx"))
        assert retrieve(db, "What is hypertension?")
    finally:
        semantic.model.cache_clear()


@pytest.mark.skipif(not list(get_settings().model_dir.rglob("*.onnx")), reason="search model not downloaded")
def test_the_real_model_understands_a_reworded_question(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "semantic_search", True)
    semantic.model.cache_clear()
    try:
        assert semantic.embed_missing(db) > 0
        question = "How far back does HbA1c look?"  # word matching alone misses this one
        assert retrieve(db, question, by_meaning=False) == []
        assert retrieve(db, question)[0].text.startswith("HbA1c")
    finally:
        semantic.model.cache_clear()
