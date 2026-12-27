"""Runs a reranker on the 50 pieces of every question, saves the new order, and scores the orders.

Run by hand: uv run python -m evals.compare_rerank STEP, where STEP is one of
  run LABEL server URL | run LABEL cross HF_NAME DEVICE [N] | tokens (chat server) | score LABEL [LABEL]
The pieces come from phase-5-pool.json (evals/make_pool.py), so no question is embedded again.
Every order is saved in evals/results/phase-5-order-LABEL.json. It never opens evals/hidden.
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
POOL_FILE = RESULTS / "phase-5-pool.json"


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def make_scorer(kind, target, device=None):
    return server_scorer(target) if kind == "server" else cross_encoder_scorer(target, device)


def run_reranker(label, scorer, extra, limit=None):
    """Order the saved 50 pieces of every question (or the first `limit`), with the seconds each took."""
    saved = read_json(POOL_FILE)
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
    saved = read_json(POOL_FILE)
    with connect() as conn:
        pieces = load_pieces(conn, {i for row in saved["rows"] for i in row["found"]})
    write_json(TOKENS, {str(i): llm.count_tokens(p["text"]) for i, p in pieces.items()})


def score_label(label):
    """Question scores for a saved order, or for "search" (saved as `found`, new orders as `order`)."""
    saved = read_json(POOL_FILE)
    tokens = read_json(TOKENS)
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
    """Seconds per question for 50 pieces. The first question is listed apart: it pays for warm-up."""
    seconds = [r["seconds"] for r in read_json(RESULTS / f"phase-5-order-{label}.json")["rows"]]
    rest = sorted(seconds[1:])
    return {
        "first": round(seconds[0], 2),
        "median": round(statistics.median(rest), 2),
        "slowest_5_percent": round(rest[int(len(rest) * 0.95)], 2),
    }


def gaps(mine, base, ks=KS):
    """The likely range (95 in 100) of mine minus base, for MRR and for "whole quote reached" at each K."""
    ids = list(base)
    return {
        "mrr_gap": bootstrap_gap([mine[i]["rr"] for i in ids], [base[i]["rr"] for i in ids]),
        "reached_gap": {
            k: bootstrap_gap(
                [int(mine[i]["reached"][k]) for i in ids], [int(base[i]["reached"][k]) for i in ids]
            )
            for k in ks
        },
    }


def compare(labels):
    """Each label against the search order, and the first label against the second (luck check)."""
    base = score_label("search")
    out = {"search": summarize(list(base.values()))}
    mines = {label: score_label(label) for label in labels}
    for label, mine in mines.items():
        out[label] = (
            summarize([mine[i] for i in base])
            | {"seconds": seconds_summary(label)}
            | gaps(mine, base)
        )
    if len(labels) == 2:
        first, second = labels
        out[f"{first}_against_{second}"] = gaps(mines[first], mines[second])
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
