"""Scores the agreement check with the model step against code alone, on the same agreements.

Run by hand: uv run python -m evals.check_with_model. It needs the chat server and the public PDFs.
The rule was fixed before the first run: keep the model step only if right answers on the public
agreements go up, with no worst mistake there and not more of them on the made ones.
"""

import json

from app import llm
from app.checked import prompt
from app.read_clause import STOPPED
from evals.check_agreements import EVALS, FOLDER, about_run, check_set, check_sets
from evals.check_labels import read_rows
from evals.check_safety import safety

# Lists of changes that builders published. Not agreements, so they do not count for the rule, but
# nobody changed the model step after reading them: a wrong "matches" there would be a warning.
REPORTS = "deviation_labels.csv"
PATH = EVALS / "results" / "phase-9-with-model.json"
# The public agreements are not ours, so the file in Git keeps only the start of a long quote.
MOST_QUOTE = 300


def replies(steps):
    """What came back, counted apart: a cut-off form or a stopped server is not a judgement."""
    return {
        "replies": len(steps),
        "cut_off": sum(s["reply"] is None and s["problem"] != STOPPED for s in steps),
        "server_stopped": sum(s["problem"] == STOPPED for s in steps),
        "quote_not_real": sum(bool(s["reply"] and s["problem"]) for s in steps),
        "longest_prompt_tokens": max((s.get("prompt_tokens", 0) for s in steps), default=0),
    }


def changed_rows(code, model):
    """The rows where the model changed the label, with both labels and the key."""
    pairs = zip(code["rows"], model["rows"], strict=True)
    return [
        {"agreement": m["agreement"], "clause": m["clause"], "expected": m["expected"]}
        | {"code": c["label"], "with_model": m["label"], "sure": m["sure"], "reason": m["reason"]}
        for c, m in pairs
        if c["label"] != m["label"]
    ]


def number_right(result):
    return int(result["totals"]["right"].split("/")[0])


def keep(code, model):
    """The rule of the first lines of this file."""
    worst = {name: model[name]["totals"]["worst_mistakes"] for name in model}
    return (
        number_right(model["public"]) > number_right(code["public"])
        and worst["public"] == 0
        and worst["made"] <= code["made"]["totals"]["worst_mistakes"]
    )


def compare(code, model):
    """Both scores of one set, the changed rows, and every row and reply."""
    steps = [step for some in model["steps"].values() for step in some]
    changed = changed_rows(code, model)
    for row in model["rows"]:
        row["quote"] = row["quote"][:MOST_QUOTE]
    scores = {"code_only": code["totals"], "with_model": model["totals"], "changed": changed}
    more = {k: model[k] for k in ("seconds", "skipped", "rows", "steps")}
    return scores | {"replies": replies(steps)} | more


def main():
    if not llm.answer_model_is_on():
        raise SystemExit(f"The chat server does not run {llm.ANSWER_MODEL}.")
    code, model = check_sets(), check_sets(use_model=True)
    result = about_run(llm.model_name()) | {"prompts": [prompt("clause")[0]]}
    result |= {"keep": keep(code, model), "safety": safety()}
    result |= {name: compare(code[name], model[name]) for name in model}
    reports = [check_set(FOLDER / "docs", read_rows(FOLDER / REPORTS), on) for on in (False, True)]
    result["reports"] = compare(*reports)
    PATH.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("keep:", result["keep"], result["safety"]["passed"])
    for name in [*model, "reports"]:
        short = ("code_only", "with_model", "changed", "replies", "seconds", "skipped")
        print(name, json.dumps({k: result[name][k] for k in short}, indent=1))


if __name__ == "__main__":
    main()
