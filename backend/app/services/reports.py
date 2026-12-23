"""PDF validation and laboratory-value extraction.

Values are copied exactly as printed. Nothing here judges whether a value is normal.
"""
import re

import pymupdf
from fastapi import HTTPException

from ..config import get_settings

NUMBER = r"[<>]?\s?\d+(?:[.,]\d+)*"
RANGE = r"(?:\d+(?:[.,]\d+)*\s?(?:-|–|to)\s?\d+(?:[.,]\d+)*|(?:<|>|<=|>=|≤|≥|upto|up to)\s?\d+(?:[.,]\d+)*)"
UNIT = r"(?:%|[A-Za-zµμ/^*0-9.]*[A-Za-zµμ/%][A-Za-zµμ/^*0-9.²³]*)"
WORDS = r"Positive|Negative|Reactive|Non[- ]?Reactive"
FLAG = r"(?:\s+(?:H|L|HH|LL|High|Low|\*)(?=\s))?"  # the laboratory's mark beside a value; never part of it
# The range is printed either after the unit or before it. A method name may follow the range.
ROW = re.compile(rf"^(?P<name>[A-Za-z][A-Za-z0-9 ()\-/,.'+]{{1,60}}?)\s*[:\s]\s*(?P<value>{NUMBER}|{WORDS}){FLAG}"
                 rf"(?:\s+\(?(?P<range_first>{RANGE})\)?\s+(?P<unit_last>{UNIT})"
                 rf"|(?:\s+(?P<unit>(?!{RANGE}){UNIT}))?(?:\s+\(?(?P<range>{RANGE})\)?)?)"
                 rf"(?:(?<=[\d)])\s+[A-Za-z][A-Za-z\-]{{2,20}})?\s*$", re.IGNORECASE)
# A positive/negative result has no unit or range, so the name must look like a test and not like a sentence.
SENTENCE = re.compile(r"\b(is|was|are|were|be|if|the|your|please|not|test(ed)?)\b", re.IGNORECASE)
DATE = re.compile(r"(?:report(?:ed)?|collect(?:ed|ion)|sample)\s*(?:date|on)?\s*[:\-]?\s*"
                  r"(\d{1,2}[\-/ ](?:\d{1,2}|[A-Za-z]{3,9})[\-/ ]\d{2,4}|\d{4}-\d{2}-\d{2})", re.IGNORECASE)
# A row without a printed range is accepted only if its unit is a laboratory unit, so prose is ignored.
LAB_UNIT = re.compile(r".*[/%].*|[munp]?g|[mu]?mol|fl|pg|m?iu|u|cumm|lakhs?|mmhg|bpm|seconds?|sec", re.IGNORECASE)
NOT_TESTS = re.compile(r"^(page|age|date|report|collect|sample|patient|name|phone|id|uhid|ref|lab no|mr)\b", re.IGNORECASE)


def rows_from_words(words: list[tuple]) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Rebuild visual rows, so that table cells on one line are read together.
    Each row is its text and the rectangle around it, in page coordinates."""
    rows: list[list[tuple]] = []
    for w in sorted(words, key=lambda w: ((w[1] + w[3]) / 2, w[0])):
        mid = (w[1] + w[3]) / 2
        if rows and abs(mid - (rows[-1][0][1] + rows[-1][0][3]) / 2) <= 3:
            rows[-1].append(w)
        else:
            rows.append([w])
    return [(" ".join(w[4] for w in sorted(r, key=lambda w: w[0])),
             (min(w[0] for w in r), min(w[1] for w in r), max(w[2] for w in r), max(w[3] for w in r)))
            for r in rows]


def on_page(page: pymupdf.Page, box: tuple) -> list[float]:
    """The rectangle as fractions of the page as displayed, so a viewer can highlight it at any zoom."""
    r = pymupdf.Rect(box) * page.rotation_matrix
    size = page.rect
    return [round(min(1.0, max(0.0, v)), 4)
            for v in (r.x0 / size.width, r.y0 / size.height, r.x1 / size.width, r.y1 / size.height)]


def parse_line(line: str, page: int, ocr: bool) -> dict | None:
    m = ROW.match(line.strip())
    if not m or NOT_TESTS.match(m["name"]) or re.search(r"\d\.\d", m["name"]):  # a number in the name: misread row
        return None
    unit, printed = m["unit_last"] or m["unit"] or "", m["range_first"] or m["range"] or ""
    qualitative = (re.fullmatch(WORDS, m["value"], re.IGNORECASE) and not unit
                   and len(m["name"].split()) <= 4 and not SENTENCE.search(m["name"]))
    if not (printed or qualitative or (unit and LAB_UNIT.fullmatch(unit))):
        return None
    missing = [key for key, found in (("unit", unit), ("range", printed)) if not found]
    return {"name": m["name"].strip(" :-"), "value": m["value"], "unit": unit,
            "reference_range": printed, "page": page, "source_line": line.strip(),
            "confidence": "low" if ocr else ("medium" if missing else "high"), "missing": missing}


def open_pdf(data: bytes) -> pymupdf.Document:
    s = get_settings()
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"The file is larger than {s.max_upload_mb} MB")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "Only PDF files are accepted")
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception:
        raise HTTPException(422, "The PDF is damaged and could not be read")
    if doc.needs_pass:
        raise HTTPException(422, "Password-protected PDFs are not supported")
    if not 0 < doc.page_count <= s.max_pdf_pages:
        raise HTTPException(422, f"The PDF must have between 1 and {s.max_pdf_pages} pages")
    return doc


def extract(doc: pymupdf.Document) -> tuple[str, dict]:
    tests, warnings, texts, unread = [], [], [], []
    for number, page in enumerate(doc, start=1):
        words, ocr = page.get_text("words"), False
        if not words:
            try:  # needs a local Tesseract installation
                words, ocr = page.get_text("words", textpage=page.get_textpage_ocr(full=True, dpi=200)), True
            except Exception:
                unread.append(number)
                continue
        lines = rows_from_words(words)
        texts.extend(text for text, _ in lines)
        tests.extend({**t, "box": on_page(page, box)} for text, box in lines if (t := parse_line(text, number, ocr)))
        if ocr:
            warnings.append(f"Page {number} was scanned and read with OCR. Check every value against the original.")
    if unread:
        warnings.append(f"Could not read scanned page(s) {', '.join(map(str, unread))}: OCR is not available.")
    if not tests:
        warnings.append("No test results could be extracted. Please refer to the original report.")
    date = next((m[1] for line in texts if (m := DATE.search(line))), "")
    status = "needs_ocr" if len(unread) == doc.page_count else ("partial" if unread or not tests else "extracted")
    return status, {"report_date": date, "tests": tests, "warnings": warnings}
