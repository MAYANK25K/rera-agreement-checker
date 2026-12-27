"""Runs Ragas once on the same 100 marked answers, with our judge model on our own server.

Run by hand: uv run --group ragas python -m evals.ragas_run WORKERS [ROWS] [try]. The server runs the
judge model with 8,192 tokens per request; "try" allows any model and writes into private/. Scores
are saved as they come, a failed one kept apart. Every outside channel of Ragas is turned off first.
"""

import csv
import math
import os
import sys
from importlib.metadata import version

import httpx

from app import llm
from evals.agreement import ANSWERS, MARKS
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json
from evals.judge_tests import run
from evals.quote_failures import piece_texts

# Ragas reads its own setting once, so these are set when this file is imported, before Ragas is.
QUIET = {
    "RAGAS_DO_NOT_TRACK": "true",
    "LANGSMITH_TRACING": "false",
    "LANGCHAIN_TRACING_V2": "false",
    "HF_HUB_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    "DO_NOT_TRACK": "1",
}
os.environ.update(QUIET)

SIZES = []
OUT = RESULTS / "phase-8-ragas.json"
TRY = RESULTS.parent.parent / "private" / "phase-8-ragas-try.json"
REPLY_TOKENS = 1024  # the default of Ragas 0.4.4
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


def remember_size(response):
    """Notes prompt plus reply of every request, so the server can be sized from real numbers."""
    response.read()
    SIZES.append((response.json().get("usage") or {}).get("total_tokens", 0))


def make_metrics(model):
    """Ragas is imported only here, after QUIET, with a plain client to our own server."""
    from openai import OpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import ContextRecall, FactualCorrectness, Faithfulness

    http = httpx.Client(timeout=llm.TIMEOUT, event_hooks={"response": [remember_size]})
    client = OpenAI(base_url=llm.LLM_URL, api_key="local", http_client=http, max_retries=1)
    judge = llm_factory(model, client=client, temperature=0.0, max_tokens=REPLY_TOKENS)
    return {
        "faithfulness": Faithfulness(llm=judge),
        # recall: is every needed fact in the answer? That is the rule of our own judge.
        "factual_correctness": FactualCorrectness(llm=judge, mode="recall"),
        "context_recall": ContextRecall(llm=judge),
    }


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


def main(workers="1", count=None, mode="all"):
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
    order = list(state["rows"])
    if mode == "try":  # the longest clause texts first, so a trial meets the worst case
        order.sort(key=lambda i: -sum(len(text) for text in contexts[i]))
    chosen = order[: int(count) if count else None]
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
