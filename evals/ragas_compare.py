"""Sets the Ragas scores beside our own marks on the same answers, and names where they differ.

Run by hand after evals/ragas_run.py: uv run python -m evals.ragas_compare. No model. A Ragas score of
1.0 counts as a pass, the same bar as ours (every fact, every claim). The mean scores need no bar.
Writes evals/results/phase-8-ragas-compare.json.
"""

import csv
from statistics import mean

from evals.agreement import ANSWERS, MARKS, cohen_kappa
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.ragas_run import OUT

# Each Ragas score, and the mark of ours that asks the same question.
PAIRS = [
    ("faithfulness", "quotes support the answer (support judge)", "support"),
    ("factual_correctness", "right answer (labeller)", "labeller"),
    ("factual_correctness", "right answer (judge)", "judge"),
    ("context_recall", "whole label quote reached (code)", "reached"),
]


def ragas_pass(value):
    return value >= 1.0


def side_by_side(rows):
    """rows: id -> {"ours": True, False or None, "value": Ragas score or None}."""
    both = {i: r for i, r in rows.items() if r["ours"] is not None and r["value"] is not None}
    ours = [bool(r["ours"]) for r in both.values()]
    theirs = [ragas_pass(r["value"]) for r in both.values()]
    try:
        kappa = round(cohen_kappa(ours, theirs), 3)
    except ValueError:
        kappa = None
    values = {
        flag: [r["value"] for r in both.values() if bool(r["ours"]) is flag]
        for flag in (True, False)
    }
    return {
        "rows": len(both),
        "agree": f"{sum(a == b for a, b in zip(ours, theirs, strict=True))}/{len(both)}",
        "kappa": kappa,
        "mean_ragas_where_ours_pass": round(mean(values[True]), 3) if values[True] else None,
        "mean_ragas_where_ours_fail": round(mean(values[False]), 3) if values[False] else None,
        "ours_pass_ragas_not": [
            i for i, r in both.items() if r["ours"] and not ragas_pass(r["value"])
        ],
        "ragas_pass_ours_not": [
            i for i, r in both.items() if not r["ours"] and ragas_pass(r["value"])
        ],
    }


def our_marks(saved):
    with MARKS.open(encoding="utf-8", newline="") as file:
        labeller = {
            m["id"]: m["mark"] == "pass" for m in csv.DictReader(file) if m["mark"] != "unsure"
        }
    rows = {r["id"]: r for r in saved["rows"]}
    return {
        # A refusal has no support mark (None), so it is left out of that pair.
        "support": {i: (r.get("support") or {}).get("pass") for i, r in rows.items()},
        "labeller": labeller,
        "judge": {i: r["verdict"]["pass"] for i, r in rows.items()},
        "reached": {i: r["quote_reached"] for i, r in rows.items()},
    }


def scored_ids(scores):
    """The fixed sample when there is one, so rows scored in a trial do not slip in."""
    return (scores.get("sample") or {}).get("ids") or list(scores["rows"])


def main():
    scores, marks = read_json(OUT), our_marks(read_json(RESULTS / ANSWERS))
    result = {"ragas": scores["ragas"], "judge_model": scores["model"]}
    result["sample"] = {k: v for k, v in (scores.get("sample") or {}).items() if k != "ids"}
    for metric, title, ours in PAIRS:
        got = {i: scores["rows"][i]["scores"].get(metric, {}) for i in scored_ids(scores)}
        rows = {i: {"ours": marks[ours].get(i), "value": g.get("value")} for i, g in got.items()}
        failed = sum(g.get("error") is not None for g in got.values())
        result[f"{metric} against {title}"] = side_by_side(rows) | {"ragas_failed": failed}
    write_json(RESULTS / "phase-8-ragas-compare.json", result)
    for name, part in result.items():
        print(name, part)


if __name__ == "__main__":
    main()
