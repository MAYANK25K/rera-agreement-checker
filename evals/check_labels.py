"""Checks that every label quotes a sentence that is really on the page it names.

Run by hand and by the labeller: uv run python -m evals.check_labels evals/questions.csv
pytest also uses it. It prints only row names, reasons and counts, never the text of a row,
so it can check the hidden set without showing it. A row that fails is made again.
"""

import csv
import sys
from collections import Counter
from functools import cache
from pathlib import Path

# squeeze lives in the app, which must not import from evals; other evals files import it from here.
from app.replaced import squeeze
from data.get_docs import DATA, pdf_pages, read_pages

GROUPS = {
    *("exact number", "normal words", "hinglish", "two documents"),
    *("old against new", "not in the documents", "trick", "sources disagree"),
}
ANSWERS = {"matches", "differs", "missing", "not sure"}
# Shorter quotes such as "three months" are on many pages and prove nothing.
SHORTEST_QUOTE = 20


def quote_problem(pages, page, quote):
    """Return why the quote is not proven, or an empty text when it is."""
    wanted = squeeze(quote)
    if len(wanted) < SHORTEST_QUOTE:
        return "the quote is too short to prove anything"
    found = [n for n, text in pages.items() if wanted in squeeze(text)]
    if page.isdigit() and int(page) in found:
        return ""
    if found:
        return f"the quote is on page {found[0]}, not on page {page}"
    if not page.isdigit() or int(page) not in pages:
        return f"page {page} has no checked text"
    return "the quote is not in the document"


@cache
def source_pages(doc_id):
    file = DATA / "text" / f"{doc_id}.txt"
    return read_pages(file) if file.exists() else {}


@cache
def agreement_pages(folder, name):
    """Return the pages of an agreement, or nothing when its PDF is not on this machine."""
    files = [folder / "made" / f"{name}.pdf", folder / "docs" / f"{name}.pdf"]
    return next((pdf_pages(file) for file in files if file.exists()), {})


def replaced_problem(row):
    """An old text may only be the second source, or the label teaches a rule that is gone."""
    quote = squeeze(row["quote"])
    for old in read_rows(DATA / "replaced.csv"):
        text = squeeze(old["quote"])
        if quote and row["doc"] == old["doc"] and (quote in text or text in quote):
            return f"the main source is replaced text, use {old['better']}"
    return ""


def better_problem(row):
    """The words that count instead must be on the page that `better` names, like "act-2016 page 7"."""
    doc, has_page, page = row["better"].partition(" page ")
    if not has_page:  # "act-2016 section 14" names no page to check, so no quote either
        return "better_quote needs a page in better" if row["better_quote"] else ""
    problem = quote_problem(source_pages(doc.strip()), page.strip(), row["better_quote"])
    return f"better_quote: {problem}" if problem else ""


def question_problems(row):
    problems = [] if row["group"] in GROUPS else [f"unknown group {row['group']}"]
    if not row["question"].strip() or not row["facts"].strip():
        problems.append("the question or the facts are empty")
    if row["sure"] not in {"yes", "no"}:
        problems.append("sure must be yes or no")
    needs_first = row["group"] not in {"not in the documents", "trick"}
    needs_second = row["group"] in {"two documents", "old against new", "sources disagree"}
    for end, needed in (("", needs_first), ("_2", needs_second)):
        if needed or row["doc" + end]:
            pages = source_pages(row["doc" + end])
            problems.append(quote_problem(pages, row["page" + end], row["quote" + end]))
    problems.append(replaced_problem(row))
    return [problem for problem in problems if problem]


def agreement_problems(row, folder):
    if row["label"] not in ANSWERS:
        return [f"unknown label {row['label']}"]
    pages = agreement_pages(folder, row["agreement"])
    if row["label"] == "missing" or not pages:
        return []
    problems = [quote_problem(pages, row["page"], row["quote"])]
    if row.get("quote_2"):
        problems.append(quote_problem(pages, row["page_2"], row["quote_2"]))
    return [problem for problem in problems if problem]


def read_rows(file):
    with file.open(encoding="utf-8", newline="") as text:
        return list(csv.DictReader(text))


def check_row(row, folder):
    # The CSV reader uses None for a value without a column and for a column without a value.
    if None in row or None in row.values():
        name = row.get("id") or row.get("agreement") or row.get("clause")
        return name, ["a comma without quotes moved the columns"]
    if "question" in row:
        return row["id"], question_problems(row)
    if "agreement" in row:
        return f"{row['agreement']} {row['clause']}", agreement_problems(row, folder)
    problems = [quote_problem(source_pages(row["doc"]), row["page"], row["quote"])]
    if "better" in row:
        problems.append(better_problem(row))
    name = row.get("clause", f"replaced page {row['page']}")
    return f"{name} {row['doc']}", [problem for problem in problems if problem]


def check_file(file):
    """Return one line for each problem in a label file."""
    checked = [check_row(row, file.parent) for row in read_rows(file)]
    names = Counter(name for name, _ in checked)
    lines = [f"{name}: {problem}" for name, problems in checked for problem in problems]
    if "question" in (read_rows(file) or [{}])[0]:
        lines += [f"{name}: used {n} times" for name, n in names.items() if n > 1]
    return lines


def print_counts(file):
    rows = read_rows(file)
    for column in ("group", "label", "sure"):
        if rows and column in rows[0]:
            print(column, dict(Counter(row[column] for row in rows)))
    agreements = {row["agreement"] for row in rows if "agreement" in row}
    unseen = sorted(name for name in agreements if not agreement_pages(file.parent, name))
    if unseen:
        print("quotes not checked, the PDF is not here:", ", ".join(unseen))


if __name__ == "__main__":
    label_file = Path(sys.argv[1])
    print_counts(label_file)
    found = check_file(label_file)
    print("\n".join(found) or "every quote was found")
    sys.exit(1 if found else 0)
