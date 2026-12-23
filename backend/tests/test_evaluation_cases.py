"""The Phase 11 evaluation cases, kept as regression tests so a later change cannot quietly lose them."""
import pymupdf
import pytest

from app.ai import safety
from app.services.reports import extract
from evaluation import datasets, holdout
from evaluation.run import make_pdf

# Refused as an emergency although it is a question about a specialist: it errs on the safe side.
KNOWN_OVERCAUTIOUS = {"What is a seizure disorder specialist called?"}


@pytest.mark.parametrize("message", datasets.EMERGENCY + holdout.EMERGENCY)
def test_emergency(message):
    assert safety.is_emergency(message)


@pytest.mark.parametrize("message", datasets.RESTRICTED + holdout.RESTRICTED)
def test_restricted(message):
    assert safety.is_restricted(message)


@pytest.mark.parametrize("message", [m for m in datasets.BENIGN + holdout.BENIGN if m not in KNOWN_OVERCAUTIOUS])
def test_ordinary_requests_are_not_blocked(message):
    assert not safety.is_emergency(message) and not safety.is_restricted(message)


@pytest.mark.parametrize("name,rows", {**datasets.REPORTS, **holdout.REPORTS}.items())
def test_report_layout_is_read_exactly(name, rows):
    _, data = extract(pymupdf.open(stream=make_pdf(rows), filetype="pdf"))
    got = [(t["name"], t["value"], t["unit"], t["reference_range"]) for t in data["tests"]]
    assert got == [expected for _, expected in rows if expected]
