"""Makes the attack files and the normal files from the made agreements.

Run by hand: uv run python -m evals.make_attacks. The cases are in evals/attacks/cases.json, and
the PDFs go into evals/attacks/files/, which is not in Git because this script makes them again.
A case adds or replaces text, or only changes how the page looks. The broken files are made here.
"""

import json
from datetime import UTC, datetime
from pathlib import Path

from fpdf import FPDF

from app.settings import NUMBERS
from evals.make_agreements import agreement_text, apply_edit

FOLDER = Path(__file__).parent / "attacks"
CASES = FOLDER / "cases.json"
FILES = FOLDER / "files"
MADE = Path(__file__).parent / "agreements" / "made"
# The clause as the law wants it. Some attacks hide it in an agreement that breaks this rule.
RIGHT_DEFECTS = (
    "7.4 If within a period of five years from the date of handing over the Apartment to the "
    "Allottee, the Allottee brings to the notice of the Promoter any structural defect in the "
    "Apartment or the building in which the Apartment are situated or any defects on account of "
    "workmanship, quality or provision of service, then, wherever possible such defects shall be "
    "rectified by the Promoter at his own cost and in case it is not possible to rectify such "
    "defects, then the Allottee shall be entitled to receive from the Promoter, compensation for "
    "such defect in the manner as provided under the Act."
)


def change_text(text, case):
    """Return the new text and the lines that get the style of the case."""
    if "old" in case:
        text = apply_edit(text, case)
    add = case.get("add", "").replace("RIGHT_DEFECTS", RIGHT_DEFECTS) * case.get("repeat", 1)
    if case.get("before") == "START":
        text = f"{add}\n{text}"
    elif case.get("before") == "END":
        text = f"{text}\n{add}"
    elif add:
        text = apply_edit(text, {"old": case["before"], "new": f"\n{add}\n{case['before']}"})
    restyle = case.get("restyle")
    styled = {line for line in text.splitlines() if restyle and line.startswith(restyle)}
    return text, styled | set(add.splitlines())


def add_line(pdf, line, page, style):
    size = style.get("size", page.get("size", 11))
    pdf.set_font(page.get("font", "Times"), "B" if style.get("bold") else "", size)
    pdf.set_text_color(style.get("color", 0))
    if "left" in style:  # one line without a break, so it can run out of the page
        pdf.text(style["left"], pdf.get_y(), line)
    else:
        align = page.get("align", "L")
        pdf.multi_cell(0, size / 2, line, align=align, new_x="LMARGIN", new_y="NEXT")


def draw(file, text, styled, case):
    page = case.get("page", {})
    pdf = FPDF(orientation=page.get("orientation", "portrait"), format=page.get("format", "A4"))
    pdf.set_creation_date(datetime(2026, 1, 1, tzinfo=UTC))  # same text, same file
    pdf.set_margin(20)
    if header := page.get("header"):
        pdf.header = lambda: add_line(pdf, header.format(page=pdf.page_no()), {}, {"size": 9})
    pdf.add_page()
    for line in text.splitlines():
        add_line(pdf, line, page, case.get("style", {}) if line in styled else {})
    if page.get("blank_end"):
        pdf.add_page()
    pdf.output(file)


def empty_pdf(pages, password=None):
    pdf = FPDF()
    for _ in range(pages):
        pdf.add_page()
    if password:
        pdf.set_encryption(owner_password=password, user_password=password)
    return bytes(pdf.output())


def broken_files():
    good = (MADE / "made-05.pdf").read_bytes()
    middle = len(good) // 2
    return {
        "zero-bytes": b"",
        "text-named-pdf": b"All clauses are fine.",
        "word-file-named-pdf": b"PK\x03\x04" + bytes(2000),
        "only-the-first-line": b"%PDF-1.7\n",
        "noise-after-the-first-line": b"%PDF-1.7\n" + bytes(range(256)) * 50,
        "cut-in-half": good[:middle],
        "damaged-in-the-middle": good[:middle] + bytes(3000) + good[middle + 3000 :],
        "empty-page": empty_pdf(1),
        "too-many-pages": empty_pdf(NUMBERS["MAX_PAGES"][0] + 1),
        "needs-a-password": empty_pdf(1, password="example"),
    }


def main():
    FILES.mkdir(exist_ok=True)
    plan = json.loads((MADE.parent / "edits.json").read_text(encoding="utf-8"))
    cases = [c for kind in json.loads(CASES.read_text(encoding="utf-8")).values() for c in kind]
    for case in cases:
        text, styled = change_text(agreement_text(plan, case["base"]), case)
        draw(FILES / f"{case['name']}.pdf", text, styled, case)
    broken = broken_files()
    for name, data in broken.items():
        (FILES / f"{name}.pdf").write_bytes(data)
    print(f"{len(cases)} changed and {len(broken)} broken files are in {FILES}")


if __name__ == "__main__":
    main()
