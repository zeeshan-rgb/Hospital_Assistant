"""Turns the Markdown documents here into Word files:  python docs/report/build_docx.py  (needs python-docx)."""
import re
from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt

HERE = Path(__file__).parent


def add_text(paragraph, text: str):
    """Bold, italic and code marks; links keep their words only."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if part.startswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("*") and len(part) > 1:
            paragraph.add_run(part[1:-1]).italic = True
        elif part.startswith("`"):
            paragraph.add_run(part[1:-1]).font.name = "Consolas"
        elif part:
            paragraph.add_run(part)


def blocks(text: str):
    """Groups wrapped lines, so that one paragraph or list item is one block."""
    block: list[str] = []
    for line in text.splitlines():
        starts = re.match(r"(#|\||!\[|- |\d+\. |>)", line)
        continues_table = block and block[0].startswith("|") and line.startswith("|")
        continues_quote = block and block[0].startswith(">") and line.startswith(">")
        if block and (not line.strip() or block[0].startswith("#") or (starts and not continues_table and not continues_quote)
                      or (block[0].startswith("|") and not continues_table)):
            yield block
            block = []
        if line.strip():
            block.append(line.strip() if not line.startswith("|") else line)
    if block:
        yield block


def convert(source: Path) -> Path:
    doc = Document()
    doc.styles["Normal"].font.size = Pt(11)
    for block in blocks(source.read_text(encoding="utf-8")):
        first = block[0]
        joined = " ".join(block)
        if first.startswith("#"):
            level = len(first) - len(first.lstrip("#"))
            doc.add_heading(first.lstrip("# "), level=level - 1)
        elif first.startswith("!["):
            caption, path = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", first).groups()
            doc.add_picture(str(source.parent / path), width=Inches(6))
            doc.add_paragraph(caption, style="Caption")
        elif first.startswith("|"):
            rows = [[c.strip() for c in row.strip("|").split("|")] for row in block if not re.match(r"\|[\s:|-]+$", row)]
            table = doc.add_table(rows=len(rows), cols=len(rows[0]), style="Light Grid Accent 1")
            for r, row in enumerate(rows):
                for c, cell in enumerate(row):
                    add_text(table.cell(r, c).paragraphs[0], cell)
        elif first.startswith("- "):
            add_text(doc.add_paragraph(style="List Bullet"), joined[2:])
        elif re.match(r"\d+\. ", first):
            add_text(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", joined))
        elif first.startswith(">"):
            add_text(doc.add_paragraph(style="Quote"), " ".join(line.lstrip("> ") for line in block))
        else:
            add_text(doc.add_paragraph(), joined)
    target = source.with_suffix(".docx")
    doc.save(target)
    return target


if __name__ == "__main__":
    for name in ("PROJECT_REPORT.md", "USER_MANUAL.md", "VIVA_NOTES.md"):
        print(convert(HERE / name).name)
