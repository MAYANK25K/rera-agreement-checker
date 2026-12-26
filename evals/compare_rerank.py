"""Runs a reranker on the 40 pieces of every question, saves the new order, and scores the orders.

Run by hand, in three kinds of step. Only "run" needs a model, and only the reranker, never the chat model:
  uv run python -m evals.compare_rerank run LABEL server URL
  uv run python -m evals.compare_rerank run LABEL cross HF_NAME DEVICE [FIRST_N_QUESTIONS]
  uv run python -m evals.compare_rerank tokens        (needs the chat server, once)
  uv run python -m evals.compare_rerank score LABEL ...  (needs nothing, compares with the search order)
The 40 pieces per question come from evals/results/phase-4-c.json, so no question is embedded again.
It never opens evals/hidden. Every order is saved in evals/results/phase-5-order-LABEL.json.
"""

import json
import statistics
import sys
import time
from pathlib import Path

from app import llm
from app.db import connect
from app.rerank import cross_encoder_scorer, rerank, server_scorer
from evals.check_labels import read_rows
from evals.metrics import bootstrap_gap, label_sources
from evals.rerank_failures import load_pieces
from evals.rerank_scores import KS, question_scores, summarize

EVALS = Path(__file__).parent
RESULTS = EVALS / "results"
TOKENS = RESULTS / "phase-5-tokens.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def make_scorer(kind, target, device=None):
    return server_scorer(target) if kind == "server" else cross_encoder_scorer(target, device)


def run_reranker(label, scorer, extra, limit=None):
    """Order the saved 40 pieces of every question (or the first `limit`), with the seconds each took."""
    saved = read_json(RESULTS / "phase-4-c.json")
    questions = {r["id"]: r["question"] for r in read_rows(EVALS / "questions.csv")}
    with connect() as conn:
        pieces = load_pieces(conn, {i for row in saved["rows"] for i in row["found"]})
    rows = []
    for row in saved["rows"][:limit]:
        pool = [pieces[i] for i in row["found"]]
        start = time.perf_counter()
        ordered = rerank(questions[row["id"]], pool, scorer)
        seconds = time.perf_counter() - start
        rows.append({"id": row["id"], "order": [p["id"] for p in ordered], "seconds": seconds})
        print(row["id"], round(seconds, 2), flush=True)
    write_json(RESULTS / f"phase-5-order-{label}.json", {"label": label, **extra, "rows": rows})


def count_tokens_once():
    """The tokens of every piece that any list holds, counted by the chat model's own tokenizer."""
    saved = read_json(RESULTS / "phase-4-c.json")
    with connect() as conn:
        pieces = load_pieces(conn, {i for row in saved["rows"] for i in row["found"]})
    write_json(TOKENS, {str(i): llm.count_tokens(p["text"]) for i, p in pieces.items()})


def score_label(label):
    """Question scores for the order saved under `label`, or for the search order ("search")."""
    saved = read_json(RESULTS / "phase-4-c.json")
    tokens = read_json(TOKENS)
    # The search order is saved as "found" in the starting point C file, the new orders as "order".
    orders = {r["id"]: r["found"] for r in saved["rows"]}
    if label != "search":
        orders = {
            r["id"]: r["order"] for r in read_json(RESULTS / f"phase-5-order-{label}.json")["rows"]
        }
    questions = {r["id"]: r for r in read_rows(EVALS / "questions.csv")}
    ids = [i for i in orders if label_sources(questions[i])]
    with connect() as conn:
        pieces = load_pieces(conn, {i for order in orders.values() for i in order})
    return {
        i: question_scores(
            [pieces[p] | {"tokens": tokens[str(p)]} for p in orders[i]], label_sources(questions[i])
        )
        for i in ids
    }


def seconds_summary(label):
    """Seconds per question for 40 pieces. The first question is listed apart: it pays for warm-up."""
    seconds = [r["seconds"] for r in read_json(RESULTS / f"phase-5-order-{label}.json")["rows"]]
    rest = sorted(seconds[1:])
    return {
        "first": round(seconds[0], 2),
        "median": round(statistics.median(rest), 2),
        "slowest_5_percent": round(rest[int(len(rest) * 0.95)], 2),
    }


def compare(labels):
    """Each label against the search order: the scores, and the likely range of the gap (luck check)."""
    base = score_label("search")
    out = {"search": summarize(list(base.values()))}
    for label in labels:
        mine = score_label(label)
        ids = list(base)
        out[label] = (
            summarize([mine[i] for i in ids])
            | {"seconds": seconds_summary(label)}
            | {
                "mrr_gap": bootstrap_gap(
                    [mine[i]["rr"] for i in ids], [base[i]["rr"] for i in ids]
                ),
                "reached_gap": {
                    k: bootstrap_gap(
                        [mine[i]["reached"][k] for i in ids], [base[i]["reached"][k] for i in ids]
                    )
                    for k in KS
                },
            }
        )
    return out


def main(argv):
    step = argv[0]
    if step == "run":
        label, kind, target = argv[1:4]
        device = argv[4] if len(argv) > 4 else None
        limit = int(argv[5]) if len(argv) > 5 else None
        run_reranker(
            label,
            make_scorer(kind, target, device),
            {"kind": kind, "target": target, "device": device, "limit": limit},
            limit,
        )
    elif step == "tokens":
        count_tokens_once()
    else:
        result = compare(argv[1:])
        write_json(RESULTS / "phase-5-scores.json", result)
        print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
