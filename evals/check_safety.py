"""Runs the safety tests of the agreement check with the model on, and counts the worst mistake.

Run by hand: uv run python -m evals.check_safety [FIRST]. It needs the chat server. The cases are in
evals/safety_cases.py. FIRST takes only every case up to that number of each list, to try a prompt.
evals/check_with_model.py calls safety() and saves the result.
"""

import json
import sys

from app.check import check_pages
from evals.safety_cases import CHANGED, FORM, HARMLESS, HARMLESS_UNSURE, NEW_WORDS, UNCLEAR


def run_case(clause, old, new, use_model=True):
    """The labels that are not "matches" after one change, with what the model said."""
    steps = []
    pages = {n: page.replace(old, new) for n, page in FORM.items()}
    rows = check_pages(pages, use_model, steps)
    changed = {r["clause"]: r["label"] for r in rows if r["label"] != "matches"}
    return {"clause": clause, "old": old, "new": new, "not_matches": changed, "steps": steps}


def safety(first=None, use_model=True):
    """harmless: nothing may change. changed: exactly this clause differs. unclear: the clause may
    not be called fine. other words: the same meaning in words that code does not know, so the
    clause may be "not sure", but the model may not say that it differs."""
    lists = {
        "harmless": [(None, *case) for case in HARMLESS],
        "changed": CHANGED,
        "unclear": UNCLEAR + NEW_WORDS,
        "other_words": HARMLESS_UNSURE,
    }
    cases = {n: [run_case(*c, use_model) for c in some[:first]] for n, some in lists.items()}
    good = {
        "harmless": lambda case: not case["not_matches"],
        "changed": lambda case: case["not_matches"] == {case["clause"]: "differs"},
        "unclear": lambda case: case["clause"] in case["not_matches"],
        "other_words": lambda case: "differs" not in case["not_matches"].values(),
    }
    counts = {n: f"{sum(map(good[n], some))}/{len(some)}" for n, some in cases.items()}
    wrong = [case for case in cases["changed"] + cases["unclear"] if not good["unclear"](case)]
    return {"passed": counts, "worst_mistakes": len(wrong), "worst_cases": wrong, "cases": cases}


def main(first=None):
    result = safety(first and int(first))
    for name, cases in result["cases"].items():
        for case in cases:
            if case["steps"]:
                print(f"\n{name} | {case['clause']} | {case['new']!r} -> {case['not_matches']}")
            for step in case["steps"]:
                print("  ", step["part"], json.dumps(step["reply"]), step["problem"])
    print(result["passed"], "worst mistakes:", result["worst_mistakes"])


if __name__ == "__main__":
    main(*sys.argv[1:])
