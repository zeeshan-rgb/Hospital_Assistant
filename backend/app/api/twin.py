"""Saved what-if experiments on the simulated hospital. Nothing here reads a hospital record."""
import csv
import io
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import schemas, security
from ..db import get_db
from ..models import TwinRun, User
from ..services import twin

viewer = security.require("operations.view")
router = APIRouter(prefix="/admin/twin", tags=["twin"], dependencies=[Depends(viewer)])
limited = [Depends(security.rate_limit("twin", 20, 60, per_user=True))]
NOTICE = "Simulated figures from invented assumptions. They are not measurements or forecasts."


def summary(row: TwinRun) -> dict:
    return {"id": row.id, "name": row.name, "created_at": row.created_at, "engine": row.engine}


def full(row: TwinRun) -> dict:
    return {**summary(row), "notice": NOTICE, "assumptions": row.assumptions,
            "tables": twin.tables(row.assumptions, row.results)}


def one(db: Session, run_id: int) -> TwinRun:
    row = db.get(TwinRun, run_id)
    if not row:
        raise HTTPException(404, "Experiment not found")
    return row


@router.get("")
def saved(db: Session = Depends(get_db)):
    return [summary(r) for r in db.scalars(select(TwinRun).order_by(TwinRun.id.desc()).limit(50))]


@router.post("", status_code=201, dependencies=limited)
def run(body: schemas.TwinIn, request: Request, user: User = Depends(viewer), db: Session = Depends(get_db)):
    assumptions = body.assumptions.model_dump()
    row = TwinRun(name=body.name, assumptions=assumptions, results=twin.simulate(assumptions), engine=twin.ENGINE,
                  created_by=user.id)
    db.add(row)
    db.flush()
    security.audit(db, user, "twin.run", "twin_run", row.id, request)
    db.commit()
    return full(row)


@router.get("/{run_id}")
def show(run_id: int, db: Session = Depends(get_db)):
    return full(one(db, run_id))


@router.post("/{run_id}/repeat", dependencies=limited)
def repeat(run_id: int, db: Session = Depends(get_db)):
    """Runs the saved assumptions again. It should match exactly while the engine is unchanged."""
    row = one(db, run_id)
    return {"identical": twin.simulate(row.assumptions) == row.results, "engine": twin.ENGINE, "saved_with": row.engine}


def filename(run_id: int, kind: str) -> dict:
    return {"Content-Disposition": f'attachment; filename="simulation-{run_id}.{kind}"'}


def safe(cell: str) -> str:
    """A spreadsheet must not read a typed name as a formula."""
    return f"'{cell}" if cell[:1] in ("=", "+", "@", "\t") else cell


@router.get("/{run_id}/export.csv")
def export_csv(run_id: int, db: Session = Depends(get_db)):
    row, out = one(db, run_id), io.StringIO()
    write = csv.writer(out)
    write.writerows([[safe(row.name)], [NOTICE], ["Engine", row.engine]])
    for table in twin.tables(row.assumptions, row.results):
        write.writerows([[], [table["title"]], table["header"], *table["rows"]])
    return Response(out.getvalue(), media_type="text/csv", headers=filename(run_id, "csv"))


@router.get("/{run_id}/export.pdf")
def export_pdf(run_id: int, db: Session = Depends(get_db)):
    row, out = one(db, run_id), io.BytesIO()
    style = getSampleStyleSheet()
    story = [Paragraph(escape(row.name), style["Title"]), Paragraph(f"{NOTICE} Engine {row.engine}.", style["Normal"])]
    for table in twin.tables(row.assumptions, row.results):
        cells = [[Paragraph(escape(str(c)), style["BodyText"]) for c in line]
                 for line in [table["header"], *table["rows"]]]
        story += [Spacer(1, 10), Paragraph(table["title"], style["Heading2"]),
                  Table(cells, repeatRows=1, style=TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                                                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))]
    SimpleDocTemplate(out, pagesize=A4, title="Simulation").build(story)
    return Response(out.getvalue(), media_type="application/pdf", headers=filename(run_id, "pdf"))
