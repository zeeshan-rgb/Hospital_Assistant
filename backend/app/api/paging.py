"""Limit/offset paging. The body stays a plain list; the full count travels in X-Total-Count."""
from fastapi import Response
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session


class Page:
    def __init__(self, default: int, maximum: int = 500):
        self.default, self.maximum = default, maximum

    def apply(self, db: Session, response: Response, query: Select, limit: int | None, offset: int) -> Select:
        total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
        response.headers["X-Total-Count"] = str(total)
        return query.limit(max(1, min(limit or self.default, self.maximum))).offset(max(0, offset))
