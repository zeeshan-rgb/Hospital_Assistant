from dataclasses import dataclass

import numpy as np
from sqlalchemy import literal, select
from sqlalchemy.orm import Session

from ..models import KnowledgeChunk
from . import semantic
from .embeddings import embed, tokens

MIN_COVERAGE = 0.6  # share of the question's content words that a passage must contain


@dataclass
class Passage:
    chunk_id: int
    text: str
    score: float
    title: str
    publisher: str
    source_url: str
    published_on: str
    version: str
    page: int

    def reference(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if k != "score"}


def retrieve(db: Session, query: str, limit: int = 3, by_meaning: bool = True) -> list[Passage]:
    """A passage must share enough of the question's words or, with the model, be close enough in meaning."""
    wanted = set(tokens(query))
    meaning = semantic.embed(query) if by_meaning else None
    if not wanted and meaning is None:
        return []
    candidates = select(KnowledgeChunk, literal(None))
    found = {}
    if wanted:
        nearest = candidates.order_by(KnowledgeChunk.embedding.cosine_distance(embed(query))).limit(30)
        found = {chunk.id: (chunk, None) for chunk, _ in db.execute(nearest)}
    if meaning is not None:
        distance = KnowledgeChunk.semantic.cosine_distance(meaning)
        close = select(KnowledgeChunk, distance).where(KnowledgeChunk.semantic.is_not(None))
        found |= {chunk.id: (chunk, 1 - float(d)) for chunk, d in db.execute(close.order_by(distance).limit(30))}
    scored = []
    for chunk, similarity in found.values():
        d = chunk.document
        coverage = len(wanted & set(tokens(f"{d.title} {chunk.content}"))) / len(wanted) if wanted else 0.0
        if coverage < MIN_COVERAGE and (similarity or 0) < semantic.MIN_SIMILARITY:
            continue
        heading = set(tokens(chunk.content.split("\n", 1)[0]))  # a passage about the term beats a mention
        shared = len(wanted & heading) / len(wanted | heading) if wanted | heading else 0.0
        if similarity is None:
            similarity = float(np.dot(embed(query), chunk.embedding))  # unit vectors: this is the cosine
        scored.append(Passage(chunk.id, chunk.content, coverage + shared + similarity, d.title, d.publisher,
                              d.source_url, d.published_on, d.version, chunk.page))
    return sorted(scored, key=lambda p: -p.score)[:limit]
