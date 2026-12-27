"""Sets the Ragas scores beside our own marks on the same answers, and names where they differ.

Run by hand after evals/ragas_run.py and evals/ragas_why.py: uv run python -m evals.ragas_compare.
No model, but the database (clause texts). A Ragas score of 1.0 counts as a pass, the same bar as
ours (every fact, every claim). Writes evals/results/phase-8-ragas-compare.json.
"""

import csv
from statistics import mean

from evals.agreement import ANSWERS, MARKS, cohen_kappa
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.metrics import is_right, label_sources
from evals.quote_failures import piece_texts
from evals.ragas_run import OUT
from evals.ragas_why import WHY, why_counts

# Each Ragas score, and the mark of ours that asks the same question.
PAIRS = [
    ("faithfulness", "quotes support the answer (support judge)", "support"),
    ("factual_correctness", "right answer (labeller)", "labeller"),
    ("factual_correctness", "right answer (judge)", "judge"),
    ("context_recall", "whole label quote reached (code)", "reached"),
]
WHY_SCORES = ("faithfulness", "factual_correctness")  # the two that evals/ragas_why.py makes again


def ragas_pass(value):
    return value >= 1.0


def side_by_side(rows):
    """rows: id -> {"ours": True, False or None, "value": Ragas score or None}."""
    both = {i: r for i, r in rows.items() if r["ours"] is not None and r["value"] is not None}
    ours = [bool(r["ours"]) for r in both.values()]
    theirs = [ragas_pass(r["value"]) for r in both.values()]
    try:
        kappa = round(cohen_kappa(ours, theirs), 3) + 0.0  # + 0.0 turns -0.0 into 0.0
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


def coverage(scores):
    """How many drawn rows Ragas tried (a broken score counts as tried), and the groups it missed."""
    ids = scored_ids(scores)
    tried = [i for i in ids if scores["rows"][i]["scores"]]
    groups = dict.fromkeys(scores["rows"][i]["group"] for i in ids)
    missed = [g for g in groups if all(scores["rows"][i]["group"] != g for i in tried)]
    return {"drawn": len(ids), "reached": len(tried), "groups_without_scores": missed}


def label_parts_sent(row, label, pieces):
    """For each source of the label: was a piece holding part of its quote sent to the model?"""
    sent = [pieces[t["id"]] for t in row["texts"]]
    return [any(is_right(p, [source]) for p in sent) for source in label_sources(label)]


def why_summary(why, scores):
    """The counts of evals/ragas_why.py for each answer, and whether its steps give the saved score."""
    summary = {}
    for i, steps in why.items():
        counts, saved = why_counts(steps), scores["rows"][i]["scores"]
        values = [(saved.get(m) or {}).get("value") for m in WHY_SCORES]
        made = [counts[m] for m in WHY_SCORES]
        same = all(v is not None and round(v, 2) == m for v, m in zip(values, made, strict=True))
        summary[i] = counts | {"same_as_saved": same}
    return summary


def recall_reasons(saved, ids):
    """Where Ragas finds the facts in the pieces but ours says the label quote did not reach."""
    labels = {r["id"]: r for r in read_rows(MARKS.parent / "questions.csv")}
    rows, pieces = {r["id"]: r for r in saved["rows"]}, piece_texts(saved)  # needs the database
    return {i: label_parts_sent(rows[i], labels[i], pieces) for i in ids}


def main():
    scores, saved = read_json(OUT), read_json(RESULTS / ANSWERS)
    marks = our_marks(saved)
    result = {"ragas": scores["ragas"], "judge_model": scores["model"]}
    result["sample"] = {k: v for k, v in (scores.get("sample") or {}).items() if k != "ids"}
    result["sample"] |= coverage(scores)
    for metric, title, ours in PAIRS:
        got = {i: scores["rows"][i]["scores"].get(metric, {}) for i in scored_ids(scores)}
        rows = {i: {"ours": marks[ours].get(i), "value": g.get("value")} for i, g in got.items()}
        failed = sum(g.get("error") is not None for g in got.values())
        result[f"{metric} against {title}"] = side_by_side(rows) | {"ragas_failed": failed}
    recall = result[f"context_recall against {PAIRS[-1][1]}"]
    recall["part_of_label_quote_sent"] = recall_reasons(saved, recall["ragas_pass_ours_not"])
    result["why"] = why_summary(read_json(WHY), scores) if WHY.exists() else None
    write_json(RESULTS / "phase-8-ragas-compare.json", result)
    for name, part in result.items():
        print(name, part)


if __name__ == "__main__":
    main()
