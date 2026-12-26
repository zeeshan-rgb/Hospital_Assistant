from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..ai import semantic
from ..db import get_db
from ..models import LibrarySource, User
from ..services import library

router = APIRouter(prefix="/library", tags=["research library"])
read = security.require("library.read")
manage = security.require("admin.manage")


@router.get("/search", dependencies=[Depends(read)])
def search(q: str = Query(min_length=3, max_length=200), db: Session = Depends(get_db)):
    return library.search(db, q)


@router.get("")
def sources(user: User = Depends(read), db: Session = Depends(get_db)):
    found = db.scalars(select(LibrarySource).order_by(LibrarySource.id.desc()))
    return [{"id": s.id, "title": s.title, "publisher": s.publisher, "url": s.url, "licence": s.licence,
             "status": s.status, "paragraphs": len(s.chunks)}
            for s in found if user.role == "admin" or s.status == "approved"]


@router.post("", status_code=201)
def add(body: schemas.SourceIn, request: Request, user: User = Depends(manage), db: Session = Depends(get_db)):
    parts = library.chunks(body.body)
    vectors = [semantic.embed(p) for p in parts]
    source = LibrarySource(title=body.title, publisher=body.publisher, url=body.url, licence=body.licence,
                           added_by=user.id, chunks=[
                               {"text": p, "vector": None if v is None else [float(x) for x in v]}
                               for p, v in zip(parts, vectors, strict=True)])
    db.add(source)
    db.flush()
    security.audit(db, user, "library.added", "source", source.id, request)
    db.commit()
    return {"id": source.id}


@router.post("/{source_id}/{action}")
def decide(source_id: int, action: str, request: Request, user: User = Depends(manage),
           db: Session = Depends(get_db)):
    source = db.get(LibrarySource, source_id)
    steps = {"approve": ("pending", "approved"), "withdraw": ("approved", "withdrawn")}
    if not source or action not in steps:
        raise HTTPException(404, "Source not found")
    if source.status != steps[action][0]:
        raise HTTPException(409, f"Only a {steps[action][0]} source can be {steps[action][1]}")
    source.status = steps[action][1]
    security.audit(db, user, f"library.{steps[action][1]}", "source", source.id, request)
    db.commit()
    return {"ok": True}
