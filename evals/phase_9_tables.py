"""Writes the phase 9 part of the README: the agreement check by code alone and with the model.

evals/fill_readme.py calls it. The numbers come from phase-9-code-only.json (evals/check_agreements.py),
phase-9-with-model.json (evals/check_with_model.py) and phase-9-review.json (evals/review_cases.py).
Each run shows its commit, because the rules changed after the last run with the model.
"""

import json
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
P9_START, P9_END = "<!-- phase 9: start -->", "<!-- phase 9: end -->"
SETS = ("review", "fresh")


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def row(name, commit, sets):
    """One line of the table. sets: made, public and reports totals, or None when not run."""
    cells = [name, commit]
    for totals in sets:
        cells.append(f"{totals['right']} ({totals['not_sure']} not sure)" if totals else "not run")
    cells.append(str(sum(t["worst_mistakes"] for t in sets if t)))
    return "| " + " | ".join(cells) + " |"


def check_lines(code, model):
    lines = [
        "| Run | Commit | Made agreements | Public agreements | Builder reports | Worst mistakes |",
        "|---|---|---|---|---|---|",
        row("Code alone", code["commit"], [code["made"]["totals"], code["public"]["totals"], None]),
    ]
    if model is None:
        lines.append("| Code and model | not run | not run | not run | not run | not run |")
    else:
        sets = [model[name]["with_model"] for name in ("made", "public", "reports")]
        title = f"Code and {model['model']}, prompt {', '.join(model['prompts'])}"
        lines.append(row(title, model["commit"], sets))
    for name, run in (("code alone", code), ("code and model", model)):
        if run:
            passed = ", ".join(f"{k} {v}" for k, v in run["safety"]["passed"].items())
            lines.append(
                f"\nSafety tests, {name}: {passed}; worst mistakes {run['safety']['worst_mistakes']}."
            )
    return lines


def worst_lines(code, review, with_model):
    """The worst mistake alone: a changed clause called "matches", with every case. with_model is
    phase-9-review-model.json, or None when the review sets were not run with the model."""
    cases = [c for name in ("made", "public") for c in code[name]["totals"]["worst_mistake_cases"]]
    lines = [f"- Made and public agreements, code alone: {len(cases)}."]
    lines += [f"  - {c['agreement']}, {c['clause']}: {c['quote'][:120]}" for c in cases]
    first, fresh = review["review"], review["fresh"]
    lines.append(
        f"- First review set: {first['wrong_matches']} of {first['changed']} changed clauses. "
        "The rules were fixed on these cases, so this is not a fresh test."
    )
    lines.append(
        f"- Fresh review set, never used for a change: {fresh['wrong_matches']} of "
        f"{fresh['changed']} changed clauses; {fresh['harmless_differs']} of {fresh['harmless']} "
        'harmless rewordings were called "differs".'
    )
    lines += [f"  - {c['clause']}: {c['text']}" for c in fresh["wrong_cases"]]
    if with_model:
        counts = [f"{with_model[n]['wrong_matches']} of {with_model[n]['changed']}" for n in SETS]
        lines.append(f"- With the model ({with_model['commit']}): {' and '.join(counts)}.")
    return lines


def clause_lines(code):
    made, public = (code[n]["totals"]["right_by_clause"] for n in ("made", "public"))
    lines = ["| Clause | Made, code alone | Public, code alone |", "|---|---|---|"]
    return lines + [f"| {c} | {made.get(c, '-')} | {public.get(c, '-')} |" for c in public]


def phase_9_numbers():
    names = ("code-only", "with-model", "review", "review-model")
    code, model, review, review_model = (load(f"phase-9-{n}.json") for n in names)
    lines = check_lines(code, model) + ["", "**The worst mistake, every case**", ""]
    lines += worst_lines(code, review, review_model) + [""] + clause_lines(code)
    return "\n".join(lines)
