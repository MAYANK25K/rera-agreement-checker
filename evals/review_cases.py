"""The 45 tricky clauses of the phase 9 review, each judged by hand, and a count of wrong "matches".

A reviewer who did not write the check made them from FORM in evals/safety_cases.py; the cases are
in evals/review_cases.json. "changed" and "added" change a protected clause, so "matches" is the
worst mistake there. "arguable" may be read either way and is only counted.
Run: uv run python -m evals.review_cases (code only, no model).
"""

import json
from pathlib import Path

from app.check import check_pages
from evals.safety_cases import FORM

CASES = json.loads((Path(__file__).parent / "review_cases.json").read_text(encoding="utf-8"))


def pages_of(old, new, added=""):
    """FORM with one sentence changed, or with a clause 14 on a page of its own."""
    pages = {n: page.replace(old, new) for n, page in FORM.items()}
    if added:
        pages[3] = f"14. {added}"
    return pages


def label(clause, pages):
    return next(row["label"] for row in check_pages(pages) if row["clause"] == clause)


def all_cases():
    """(name, clause, pages, changed) for each of the 45."""
    for clause, old, new in CASES["changed"]:
        yield new, clause, pages_of(old, new), True
    for clause, text in CASES["added"]:
        yield text, clause, pages_of("", "", text), True
    for clause, old, new in CASES["arguable"]:
        yield new, clause, pages_of(old, new), False


def wrong_matches():
    """The changed cases that code calls "matches"."""
    found = []
    for name, clause, pages, changed in all_cases():
        if changed and label(clause, pages) == "matches":
            found.append((clause, name))
    return found


def main():
    wrong = wrong_matches()
    for clause, name in wrong:
        print(f"matches | {clause} | {name!r}")
    changed = len(CASES["changed"]) + len(CASES["added"])
    print(f"wrong matches: {len(wrong)} of {changed} changed cases")


if __name__ == "__main__":
    main()
