"""Matching by meaning, with a small multilingual model that runs on this machine.

The application never downloads the model: `python -m scripts.get_model` does, once. Without it,
search falls back to word matching alone.
"""
import logging
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..models import KnowledgeChunk

MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"  # 0.22 GB, Apache-2.0, 384 numbers
# cosine similarity a passage needs; chosen on the question sets in evaluation/datasets.py
MIN_SIMILARITY = 0.5
log = logging.getLogger(__name__)


def load(download: bool = False):
    from fastembed import TextEmbedding

    return TextEmbedding(MODEL, cache_dir=str(get_settings().model_dir), local_files_only=not download)


@lru_cache
def model():
    """None when switched off, or when the model is not on this machine."""
    if not get_settings().semantic_search:
        return None
    try:
        return load()
    except Exception as exc:  # the library raises several kinds for a missing or broken download
        log.warning("Semantic search is off: %s", type(exc).__name__)
        return None


def embed(text: str) -> list[float] | None:
    found = model()
    if found is None:
        return None
    vector = next(iter(found.embed([text])))
    return (vector / float((vector @ vector) ** 0.5)).tolist()


def embed_missing(db: Session) -> int:
    """Fills in passages indexed before the model was there."""
    if model() is None:
        return 0
    rows = db.scalars(select(KnowledgeChunk).where(KnowledgeChunk.semantic.is_(None))).unique().all()
    for row in rows:
        row.semantic = embed(row.content)
    db.commit()
    return len(rows)
