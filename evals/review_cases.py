"""Tricky clauses made by reviewers who did not write the check, and a count of wrong "matches".

Both sets change FORM of evals/safety_cases.py. review_cases.json (45) came first and the rules were
fixed on it, so it is no longer a fresh test. fresh_cases.json (40) was written after those fixes by
a language model that did not read the matching code, and nothing was changed after its run.
Run: uv run python -m evals.review_cases [model]. Code only saves phase-9-review.json; with "model"
the chat server must run the answer model, and it saves phase-9-review-model.json.
"""

import json
import sys
from pathlib import Path

from app import llm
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


def label(clause, pages, use_model=False):
    rows = check_pages(pages, use_model)
    return next(row["label"] for row in rows if row["clause"] == clause)


def changed_cases(name="review"):
    """(name, clause, pages) for each case that changes a protected clause."""
    found = cases(name)
    for clause, old, new in found["changed"]:
        yield new, clause, pages_of(old, new)
    for clause, text in found["added"]:
        yield text, clause, pages_of("", "", text)


def wrong_matches(name="review", use_model=False):
    """The changed cases that code calls "matches", the worst mistake."""
    found = changed_cases(name)
    return [(c, text) for text, c, pages in found if label(c, pages, use_model) == "matches"]


def harmless_differs(name="fresh", use_model=False):
    """Same meaning in other words: "differs" here blocks a good clause."""
    found = cases(name).get("harmless", [])
    return [(c, n) for c, o, n in found if label(c, pages_of(o, n), use_model) == "differs"]


def score(name, use_model=False):
    found = cases(name)
    wrong = wrong_matches(name, use_model)
    result = {"changed": len(found["changed"]) + len(found["added"]), "wrong_matches": len(wrong)}
    result["wrong_cases"] = [{"clause": c, "text": t} for c, t in wrong]
    if "harmless" in found:
        differs = harmless_differs(name, use_model)
        result |= {"harmless": len(found["harmless"]), "harmless_differs": len(differs)}
    return result


def main(mode=""):
    use_model = mode == "model"
    if use_model and not llm.answer_model_is_on():
        raise SystemExit(f"The chat server does not run {llm.ANSWER_MODEL}.")
    model = llm.model_name() if use_model else None
    result = about_run(model) | {name: score(name, use_model) for name in SETS}
    path = EVALS / "results" / f"phase-9-review{'-model' if use_model else ''}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in SETS:
        print(name, f"wrong matches: {result[name]['wrong_matches']} of {result[name]['changed']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
