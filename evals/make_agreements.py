"""Makes test agreements by changing known sentences of the official model agreement.

Run by hand: uv run python -m evals.make_agreements [edits.json]. It writes one PDF for each
agreement into made/ and the answer key into made.csv, both next to the list of edits.
The key is exact because the same list makes the change and the label.
"""

import csv
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from fpdf import FPDF

from data.get_docs import DATA, pdf_pages, read_pages
from evals.check_labels import squeeze

FIRST_PAGE = 17  # the model agreement starts here in the PDF of order 60/2024
COLUMNS = ["agreement", "clause", "label", "quote", "page", "sure", "why"]
# The built-in PDF fonts know only simple marks, so curly quotes and dashes are replaced.
PLAIN = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-", "…": "..."})


def pattern(sentence):
    """Match a sentence even when the PDF broke it over several lines."""
    return r"\s+".join(re.escape(word) for word in sentence.split())


def apply_edit(text, edit):
    """Replace one sentence, or everything between two sentences."""
    if "old" in edit:
        find = pattern(edit["old"])
    else:
        find = pattern(edit["from"]) + r"[\s\S]*?" + pattern(edit["to"])
    places = len(re.findall(find, text))
    if places != 1:
        raise ValueError(f"found {places} times: {edit.get('old', edit.get('from'))[:60]}")
    return re.sub(find, lambda _: edit["new"], text)


def key_rows(name, edits, matches):
    """Return one row for each protected clause. A clause without an edit matches the rule."""
    labelled = {edit["clause"]: edit for edit in edits if "label" in edit}
    rows = []
    for clause, base_quote in matches.items():
        edit = labelled.get(clause, {"label": "matches", "new": base_quote, "why": "Not changed"})
        quote = "" if edit["label"] == "missing" else edit.get("quote", edit.get("new"))
        row = {"agreement": name, "clause": clause, "label": edit["label"], "quote": quote}
        rows.append(row | {"page": "", "sure": "yes", "why": edit["why"]})
    return rows


def write_pdf(file, text):
    pdf = FPDF()
    pdf.set_creation_date(datetime(2026, 1, 1, tzinfo=UTC))  # same text, same file
    pdf.set_margin(20)
    pdf.add_page()
    pdf.set_font("Times", size=11)
    for line in text.splitlines():
        pdf.multi_cell(0, 5.5, line, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.output(file)


def add_pages(rows, pages):
    """Find the page of each quote in the finished PDF."""
    for row in rows:
        if row["quote"]:
            wanted = squeeze(row["quote"])
            row["page"] = next((n for n, text in pages.items() if wanted in squeeze(text)), "")


def agreement_text(plan, name):
    """Return the official form with the changes of one agreement. evals/make_attacks.py uses it."""
    form = read_pages(DATA / "text" / "order-60-2024.txt")
    text = "\n".join(text for n, text in form.items() if n >= FIRST_PAGE).translate(PLAIN)
    agreement = plan["agreements"][name]
    base = [] if agreement.get("official_form") else plan["base"]
    for edit in base + [edit for edit in agreement["edits"] if "new" in edit]:
        text = apply_edit(text, edit)
    return text


def main(edits_file):
    plan = json.loads(edits_file.read_text(encoding="utf-8"))
    folder = edits_file.parent / "made"
    folder.mkdir(exist_ok=True)
    all_rows = []
    for name, agreement in plan["agreements"].items():
        write_pdf(folder / f"{name}.pdf", agreement_text(plan, name))
        rows = key_rows(name, agreement["edits"], plan["matches"])
        add_pages(rows, pdf_pages(folder / f"{name}.pdf"))
        all_rows += rows
    with (edits_file.parent / "made.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"{len(plan['agreements'])} agreements and {len(all_rows)} labels written")


if __name__ == "__main__":
    default = Path(__file__).parent / "agreements" / "edits.json"
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else default)
