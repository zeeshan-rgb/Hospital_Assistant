from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import KnowledgeChunk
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


def retrieve(db: Session, query: str, limit: int = 3) -> list[Passage]:
    """Vector search for candidates, then a word-coverage gate so weak matches are dropped."""
    wanted = set(tokens(query))
    if not wanted:
        return []
    distance = KnowledgeChunk.embedding.cosine_distance(embed(query))
    scored = []
    for chunk, dist in db.execute(select(KnowledgeChunk, distance).order_by(distance).limit(30)):
        d = chunk.document
        coverage = len(wanted & set(tokens(f"{d.title} {chunk.content}"))) / len(wanted)
        if coverage >= MIN_COVERAGE:
            heading = set(tokens(chunk.content.split("\n", 1)[0]))  # a passage about the term beats a mention
            relevance = coverage + len(wanted & heading) / len(wanted | heading) + (1 - float(dist))
            scored.append(Passage(chunk.id, chunk.content, relevance, d.title, d.publisher,
                                  d.source_url, d.published_on, d.version, chunk.page))
    return sorted(scored, key=lambda p: -p.score)[:limit]
