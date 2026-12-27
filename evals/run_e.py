"""Answers every daily question from the order of one phase 6 way: 8 pieces, with the old-rule notes.

Run by hand: uv run python -m evals.run_e WAY [nonotes] [WORKERS], for example `baseline` or `rewrite`.
The order comes from phase-6-pools.json and phase-6-pairs.json, so nothing is searched again. It needs
the chat server and the database, and never opens evals/hidden. WORKERS > 1 makes the seconds invalid.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from app import answer, llm
from app.db import connect
from app.replaced import with_notes
from evals.check_labels import read_rows
from evals.compare_questions import PAIRS, TOKENS
from evals.compare_rerank import RESULTS, read_json
from evals.metrics import label_sources, quotes_reached
from evals.question_pools import POOLS
from evals.question_scores import MAIN_K, way_orders
from evals.rerank_failures import load_pieces
from evals.run import EVALS, ask, git, totals


def sent_texts(ranked, notes, rows=None):
    """The first 8 pieces; with notes on, an old piece carries its NOTE line (app/replaced.py)."""
    chosen = ranked[:MAIN_K]
    return with_notes(chosen, rows) if notes else chosen


def answer_row(row, ranked, notes):
    texts = sent_texts(ranked, notes)
    sources = label_sources(row)
    return ask(row, texts) | {
        "texts": [{k: p[k] for k in ("id", "doc", "page", "tokens")} for p in texts],
        "noted": [p["id"] for p in texts if p.get("note")],
        "quote_reached": quotes_reached(texts, sources) if sources else None,
    }


def ranked_lists(way):
    """Per question id, the pieces of the way's pool in the reranker's order, with their tokens."""
    saved, tokens = read_json(POOLS)["rows"], read_json(TOKENS)
    pairs = {r["id"]: r for r in read_json(PAIRS)["rows"]}
    orders = {s["id"]: way_orders(s, pairs[s["id"]])[way] for s in saved}
    with connect() as conn:
        pieces = load_pieces(conn, {i for order in orders.values() for i in order})
    return {q: [pieces[i] | {"tokens": tokens[str(i)]} for i in o] for q, o in orders.items()}


def main(way, notes=True, workers=1):
    ranked = ranked_lists(way)
    questions = read_rows(EVALS / "questions.csv")
    with ThreadPoolExecutor(workers) as pool:
        rows = list(pool.map(lambda r: answer_row(r, ranked[r["id"]], notes), questions))
    reached = [r["quote_reached"] for r in rows if r["quote_reached"] is not None]
    label = f"{way}{'' if notes else '-nonotes'}"
    result = {
        "start": f"phase-6-{label}",
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": answer.VERSION,
        "way": way,
        "notes": notes,
        "workers": workers,
        "totals": totals(rows) | {"quote_reached": f"{sum(reached)}/{len(reached)}"},
        "rows": rows,
    }
    path = RESULTS / f"phase-6-answers-{label}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    args = sys.argv[1:]
    workers = int(args[-1]) if args[-1].isdigit() else 1
    main(args[0], notes="nonotes" not in args, workers=workers)
