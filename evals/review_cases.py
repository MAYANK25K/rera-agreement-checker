"""Tricky clauses made by reviewers who did not write the check, and a count of wrong "matches".

Both sets change FORM of evals/safety_cases.py. review_cases.json (45) came first and the rules were
fixed on it, so it is no longer a fresh test. fresh_cases.json (40) was written after those fixes by
an agent that did not read the matching code, and nothing was changed after its run.
Run: uv run python -m evals.review_cases (code only, no model). Saves phase-9-review.json.
"""

import json
from pathlib import Path

from app.check import check_pages
from evals.check_agreements import about_run
from evals.run import EVALS
from evals.safety_cases import FORM

HERE = Path(__file__).parent
SETS = {"review": "review_cases.json", "fresh": "fresh_cases.json"}


def cases(name="review"):
    return json.loads((HERE / SETS[name]).read_text(encoding="utf-8"))


def pages_of(old, new, added=""):
    """FORM with one sentence changed, or with a clause 14 on a page of its own."""
    pages = {n: page.replace(old, new) for n, page in FORM.items()}
    if added:
        pages[3] = f"14. {added}"
    return pages


def label(clause, pages):
    return next(row["label"] for row in check_pages(pages) if row["clause"] == clause)


def changed_cases(name="review"):
    """(name, clause, pages) for each case that changes a protected clause."""
    found = cases(name)
    for clause, old, new in found["changed"]:
        yield new, clause, pages_of(old, new)
    for clause, text in found["added"]:
        yield text, clause, pages_of("", "", text)


def wrong_matches(name="review"):
    """The changed cases that code calls "matches", the worst mistake."""
    return [(c, text) for text, c, pages in changed_cases(name) if label(c, pages) == "matches"]


def harmless_differs(name="fresh"):
    """Same meaning in other words: "differs" here blocks a good clause."""
    found = cases(name).get("harmless", [])
    return [(c, new) for c, old, new in found if label(c, pages_of(old, new)) == "differs"]


def score(name):
    found = cases(name)
    wrong = wrong_matches(name)
    result = {"changed": len(found["changed"]) + len(found["added"]), "wrong_matches": len(wrong)}
    result["wrong_cases"] = [{"clause": c, "text": t} for c, t in wrong]
    if "harmless" in found:
        differs = harmless_differs(name)
        result |= {"harmless": len(found["harmless"]), "harmless_differs": len(differs)}
    return result


def main():
    result = about_run(None) | {name: score(name) for name in SETS}
    path = EVALS / "results" / "phase-9-review.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in SETS:
        print(name, f"wrong matches: {result[name]['wrong_matches']} of {result[name]['changed']}")


if __name__ == "__main__":
    main()
