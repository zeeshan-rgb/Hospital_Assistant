"""Index approved documents:  python -m app.ai.ingest <folder>

Markdown/text files start with a header block:
    title: ...
    publisher: ...
    source_url: ...
    published_on: ...
    version: ...
    ---
PDF files take the same fields from a sidecar file named <file>.pdf.meta.
"""
import sys
from pathlib import Path

import pymupdf
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..db import get_sessionmaker
from ..models import KnowledgeChunk, KnowledgeDocument
from . import semantic
from .embeddings import embed

FIELDS = ("title", "publisher", "source_url", "published_on", "version")


def parse_meta(block: str) -> dict:
    meta = {}
    for line in block.splitlines():
        key, _, value = line.partition(":")
        if key.strip() in FIELDS:
            meta[key.strip()] = value.strip()
    if not meta.get("title") or not meta.get("publisher"):
        raise ValueError("title and publisher are required")
    return meta


def chunk(text: str, size: int = 900) -> list[str]:
    """Group whole paragraphs; a heading starts a new chunk."""
    chunks, current = [], ""
    for para in (p.strip() for p in text.split("\n\n")):
        if not para:
            continue
        if current and (para.startswith("#") or len(current) + len(para) > size):
            chunks.append(current)
            current = ""
        current = f"{current}\n{para.lstrip('# ')}".strip()
    return chunks + ([current] if current else [])


def ingest_file(db: Session, path: Path) -> int:
    if path.suffix.lower() == ".pdf":
        meta = parse_meta(Path(f"{path}.meta").read_text(encoding="utf-8"))
        with pymupdf.open(path) as doc:
            pages = [page.get_text() for page in doc]
    else:
        head, sep, body = path.read_text(encoding="utf-8").partition("\n---\n")
        if not sep:
            raise ValueError(f"{path.name}: missing header block")
        meta, pages = parse_meta(head), [body]
    version = meta.setdefault("version", "1")
    old = db.scalar(select(KnowledgeDocument.id).where(KnowledgeDocument.title == meta["title"],
                                                       KnowledgeDocument.version == version))
    if old:
        db.execute(delete(KnowledgeDocument).where(KnowledgeDocument.id == old))
    document = KnowledgeDocument(**meta)
    for number, text in enumerate(pages, start=1):
        for piece in chunk(text):
            document.chunks.append(KnowledgeChunk(page=number, ordinal=len(document.chunks), content=piece,
                                                  embedding=embed(f"{meta['title']} {piece}"),
                                                  semantic=semantic.embed(piece)))
    db.add(document)
    return len(document.chunks)


def ingest_folder(db: Session, folder: Path) -> int:
    total = sum(ingest_file(db, p) for p in sorted(folder.iterdir()) if p.suffix.lower() in (".md", ".txt", ".pdf"))
    db.commit()
    return total


if __name__ == "__main__":
    with get_sessionmaker()() as session:
        print("Indexed chunks:", ingest_folder(session, Path(sys.argv[1])))
