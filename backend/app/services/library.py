"""Search over sources an administrator has approved. It returns the passages themselves, never a summary."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ai import semantic
from ..ai.embeddings import tokens
from ..ai.retrieval import MIN_COVERAGE
from ..models import LibrarySource


def chunks(body: str) -> list[str]:
    out: list[str] = []
    for paragraph in (p.strip() for p in re.split(r"\n\s*\n", body)):
        out.extend(paragraph[i:i + 800] for i in range(0, len(paragraph), 800))
    return out


def search(db: Session, query: str, limit: int = 5) -> list[dict]:
    wanted, meaning = set(tokens(query)), semantic.embed(query)
    found = []
    for source in db.scalars(select(LibrarySource).where(LibrarySource.status == "approved")):
        for number, chunk in enumerate(source.chunks, start=1):
            coverage = len(wanted & set(tokens(f"{source.title} {chunk['text']}"))) / len(wanted) if wanted else 0
            vector = chunk.get("vector")
            near = 0.0 if meaning is None or vector is None else sum(
                a * b for a, b in zip(meaning, vector, strict=True))
            if coverage >= MIN_COVERAGE or near >= semantic.MIN_SIMILARITY:
                found.append((coverage + near, {
                    "source_id": source.id, "title": source.title, "publisher": source.publisher,
                    "url": source.url, "licence": source.licence, "paragraph": number, "text": chunk["text"]}))
    return [row for _, row in sorted(found, key=lambda pair: -pair[0])[:limit]]
