"""Runs every phase 6 way to change the question once, and scores it against the baseline.

Run by hand: uv run python -m evals.compare_questions STEP, one step at a time:
  tokens (chat server) | pools (Ollama + database) | pairs URL (reranker server) | score (database)
The model texts come from private/phase-6-prep/texts.json, made once. Results go to
evals/results/phase-6-*.json. It never opens evals/hidden.
"""

import json
import sys

from app import llm
from app.db import connect
from app.rerank import server_scorer
from app.search import RERANK_POOL
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.metrics import label_sources, quotes_reached
from evals.question_methods import METHODS
from evals.question_pools import POOLS, make_pools
from evals.question_scores import (
    MAIN_K,
    best_by_luck,
    changes,
    net_by_group,
    way_orders,
    way_summary,
)
from evals.rerank_failures import load_pieces
from evals.rerank_scores import question_scores
from evals.run import EVALS

# Made once by evals/make_texts.py with the prompts in evals/prompts/.
TEXTS = RESULTS / "phase-6-texts.json"
PAIRS, TOKENS, SCORES = (RESULTS / f"phase-6-{n}.json" for n in ("pairs", "tokens", "scores"))


def model_outputs(path=TEXTS):
    """{question id: {method: output or None}} from the saved texts."""
    out = {}
    for r in read_json(path)["rows"]:
        out.setdefault(r["id"], {})[r["method"]] = r["output"]
    return out


def count_tokens():
    """Token counts of every stored piece, by the chat model's own tokenizer (phase 5 had 459 of 743)."""
    with connect() as conn:
        texts = dict(conn.execute("SELECT id, text FROM pieces").fetchall())
    write_json(TOKENS, {str(i): llm.count_tokens(t) for i, t in sorted(texts.items())})


def all_ids(saved):
    return {i for s in saved for p in s["pools"].values() for i in p}


def scores_of(scorer, text, piece_ids, pieces):
    scores = []
    for n in range(0, len(piece_ids), RERANK_POOL):
        scores += scorer(text, [pieces[i]["text"] for i in piece_ids[n : n + RERANK_POOL]])
    return {str(i): s for i, s in zip(piece_ids, scores, strict=True)}


def score_pairs(url):
    """Each pair once: the original question with every pooled piece, each split part with its own."""
    scorer, saved = server_scorer(url), read_json(POOLS)["rows"]
    questions = {r["id"]: r["question"] for r in read_rows(EVALS / "questions.csv")}
    with connect() as conn:
        pieces = load_pieces(conn, all_ids(saved))
    out = []
    for s in saved:
        union = list(dict.fromkeys(i for p in s["pools"].values() for i in p))
        original = scores_of(scorer, questions[s["id"]], union, pieces)
        parts = [scores_of(scorer, p["text"], p["ids"], pieces) for p in s["split"]]
        out.append({"id": s["id"], "original": original, "parts": parts})
        print(s["id"], len(union), flush=True)
    write_json(PAIRS, {"url": url, "rows": out})


def scored_rows():
    """Per way, per question with a label: reached at each K, tokens, and reached in the pool."""
    saved, tokens = read_json(POOLS)["rows"], read_json(TOKENS)
    pairs = {r["id"]: r for r in read_json(PAIRS)["rows"]}
    questions = {r["id"]: r for r in read_rows(EVALS / "questions.csv")}
    with connect() as conn:
        pieces = load_pieces(conn, all_ids(saved))
    per_way, ids, groups, orders = {m: [] for m in ["baseline", *METHODS]}, [], [], {}
    for s in saved:
        sources = label_sources(questions[s["id"]])
        if not sources:
            continue
        ids.append(s["id"])
        groups.append(s["group"])
        orders[s["id"]] = way_orders(s, pairs[s["id"]])
        for m, order in orders[s["id"]].items():
            ranked = [pieces[i] | {"tokens": tokens[str(i)]} for i in order]
            per_way[m].append(
                question_scores(ranked, sources) | {"pool": quotes_reached(ranked, sources)}
            )
    return per_way, ids, groups, orders


def score_ways():
    per_way, ids, groups, orders = scored_rows()
    base = per_way["baseline"]
    was = [b["reached"][MAIN_K] for b in base]
    old = {r["id"]: r["order"] for r in read_json(RESULTS / "phase-5-order-qwen3-gpu.json")["rows"]}
    result = {
        "questions": len(ids),
        "main_k": MAIN_K,
        "baseline": {
            "reached": sum(was),
            "reached_in_pool": sum(b["pool"] for b in base),
            "by_group": net_by_group([int(x) for x in was], groups),
        },
        "baseline_first_8_differ_from_phase_5": [
            i for i in ids if orders[i]["baseline"][:8] != old[i][:8]
        ],
        "luck_best": best_by_luck(
            [changes([m["reached"][MAIN_K] for m in per_way[w]], was) for w in METHODS]
        ),
        "ways": {w: way_summary(per_way[w], base, groups, ids) for w in METHODS},
    }
    write_json(SCORES, result)
    print(json.dumps({k: v for k, v in result.items() if k != "ways"}, indent=1))
    for w, s in result["ways"].items():
        print(w, s["reached"], s["reached_in_pool"], s["gap"], len(s["won"]), len(s["lost"]))


def main(argv):
    step = argv[0]
    if step == "tokens":
        count_tokens()
    elif step == "pools":
        make_pools(model_outputs())
    elif step == "pairs":
        score_pairs(argv[1])
    else:
        score_ways()


if __name__ == "__main__":
    main(sys.argv[1:])
