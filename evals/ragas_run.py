"""Runs Ragas once on the same 100 marked answers, with our judge model on our own server.

Run by hand: uv run --group ragas python -m evals.ragas_run WORKERS [ROWS [try] | sample]. The judge
model runs with 8,192 tokens per request; "try" allows any model and writes into private/. Scores
are saved as they come, a failed one kept apart. evals/ragas_setup.py turns off every outside channel.
"""

import csv
import math
import random
import sys
from importlib.metadata import version

from app import llm
from evals.agreement import ANSWERS, MARKS
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json
from evals.judge_tests import run
from evals.quote_failures import piece_texts
from evals.ragas_setup import SIZES, make_metrics

# All 100 rows take too long on one slot (measured on 5), so "sample" scores a fixed part.
SEED, PER_GROUP = 8, 4
OUT = RESULTS / "phase-8-ragas.json"
TRY = RESULTS.parent.parent / "private" / "phase-8-ragas-try.json"
FIELDS = {
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "factual_correctness": ("response", "reference"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}
OUR_NAME = {
    "user_input": "question",
    "response": "answer",
    "retrieved_contexts": "contexts",
    "reference": "facts",
}


def inputs(name, row):
    return {field: row[OUR_NAME[field]] for field in FIELDS[name]}


def score_one(metric, name, row):
    """A score that fails or comes back empty (NaN) is kept apart, never counted as 0."""
    try:
        value = metric.score(**inputs(name, row)).value
    # A small model can break the JSON that Ragas expects, and Ragas, its parser and the client
    # raise many kinds of errors for it. Each is saved by its name and counted apart.
    except Exception as error:  # noqa: BLE001
        return {"value": None, "error": type(error).__name__}
    if value is None or math.isnan(value):
        return {"value": None, "error": "nan"}
    return {"value": float(value), "error": None}


def ragas_rows(saved, ids, facts, pieces):
    """The marked answers, each with the text of the pieces it was written from, in that order."""
    keep = ("id", "group", "question", "answer")
    return {
        r["id"]: {k: r[k] for k in keep}
        | {"facts": facts[r["id"]], "contexts": [pieces[t["id"]]["text"] for t in r["texts"]]}
        | {"scores": {}}
        for r in saved["rows"]
        if r["id"] in ids
    }


def sample(rows, per_group, seed=SEED):
    """The same rows from every group each time: per_group ids drawn with a fixed seed."""
    pick, chosen = random.Random(seed), []
    for group in dict.fromkeys(r["group"] for r in rows.values()):
        ids = sorted(i for i, r in rows.items() if r["group"] == group)
        chosen += pick.sample(ids, min(per_group, len(ids)))
    return chosen


def chosen_ids(state, contexts, count, mode):
    """The first ROWS, the longest clause texts first for a trial, or the fixed sample."""
    order = list(state["rows"])
    if mode == "try":
        order.sort(key=lambda i: -sum(len(text) for text in contexts[i]))
    if mode == "sample":
        order = sample(state["rows"], PER_GROUP)
        state["sample"] = {"seed": SEED, "per_group": PER_GROUP, "ids": order}
    return order[: int(count) if count else None]


def main(workers="1", count=None, mode="all"):
    if count == "sample":  # ragas_run WORKERS sample
        count, mode = None, "sample"
    saved = read_json(RESULTS / ANSWERS)
    model, path = llm.model_name(), TRY if mode == "try" else OUT
    if mode != "try" and model != saved["judge"]["model"]:
        raise SystemExit(
            f"The chat server must run {saved['judge']['model']}, the judge of phase 7."
        )
    with MARKS.open(encoding="utf-8", newline="") as file:
        ids = {m["id"] for m in csv.DictReader(file) if m["mark"] != "unsure"}
    facts = {r["id"]: r["facts"] for r in read_rows(MARKS.parent / "questions.csv")}
    rows = ragas_rows(saved, ids, facts, piece_texts(saved))
    # The clause texts come from the database each time; the result file keeps only the scores.
    contexts = {i: r.pop("contexts") for i, r in rows.items()}
    state = read_json(path) if path.exists() else {"model": model, "ragas": version("ragas")}
    state.setdefault("rows", rows)
    chosen = chosen_ids(state, contexts, count, mode)
    jobs = [(i, n) for i in chosen for n in FIELDS if n not in state["rows"][i]["scores"]]
    metrics = make_metrics(model)

    def work(row, name):
        return score_one(metrics[name], name, row | {"contexts": contexts[row["id"]]})

    run(state, "scores", jobs, work, int(workers), path)
    report(state, chosen)


def report(state, chosen):
    print("longest request, prompt plus reply:", max(SIZES, default=0), "tokens")
    for name in FIELDS:
        got = [state["rows"][i]["scores"].get(name) for i in chosen]
        print(name, "scored", sum(bool(g and g["error"] is None) for g in got), "of", len(got))


if __name__ == "__main__":
    main(*sys.argv[1:])
