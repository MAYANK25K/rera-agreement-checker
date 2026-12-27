"""Answers every daily question from the pieces of one order (search or a reranker) and saves the answers.

Run by hand: uv run python -m evals.run_d LABEL HOW [HOW ...], for example `search budget1500` or `qwen3-gpu k3`.
LABEL is "search" (the order of meaning search) or the label of a saved reranker order. HOW is k3
(the first 3 pieces), budget1500 (pieces until 1,500 tokens), or k5r (5 pieces, best one last).
There is no "not found" limit here. It needs the chat server and the database; never opens evals/hidden.
"""

import json
import sys
from datetime import datetime

from app import answer, llm
from app.db import connect
from evals.check_labels import read_rows
from evals.compare_rerank import POOL_FILE, RESULTS, TOKENS, read_json
from evals.metrics import fill_budget, label_sources, quotes_reached
from evals.rerank_failures import load_pieces
from evals.run import EVALS, ask, git, totals


def parse_how(how):
    """'k3' -> ('k', 3, False), 'budget1500' -> ('budget', 1500, False), 'k5r' -> ('k', 5, True)."""
    reverse = how.endswith("r")
    word = how[:-1] if reverse else how
    for kind in ("budget", "k"):
        if word.startswith(kind) and word[len(kind) :].isdigit():
            return kind, int(word[len(kind) :]), reverse
    raise ValueError(f"HOW must look like k3, budget1500 or k5r, not {how}")


def choose(ranked, kind, number, reverse=False):
    """The pieces that go to the model: the first `number`, or as many as `number` tokens hold.
    With `reverse` the best piece comes last, which tests whether the order matters."""
    chosen = ranked[:number] if kind == "k" else fill_budget(ranked, number)
    return chosen[::-1] if reverse else chosen


def orders_for(label, pool):
    if label == "search":
        return {r["id"]: r["found"] for r in pool["rows"]}
    saved = read_json(RESULTS / f"phase-5-order-{label}.json")
    if saved.get("limit"):
        raise SystemExit(
            f"{label} is a short timing run ({saved['limit']} questions), not a full order"
        )
    return {r["id"]: r["order"] for r in saved["rows"]}


def answer_row(row, ranked, how):
    texts = choose(ranked, *how)
    sources = label_sources(row)
    return ask(row, texts) | {
        "found": [p["id"] for p in ranked],
        "texts": [{k: p[k] for k in ("id", "doc", "page", "tokens")} for p in texts],
        "quote_reached": quotes_reached(texts, sources) if sources else None,
    }


def main(label, how_word):
    how = parse_how(how_word)
    pool, tokens = read_json(POOL_FILE), read_json(TOKENS)
    orders = orders_for(label, pool)
    with connect() as conn:
        pieces = load_pieces(conn, {i for order in orders.values() for i in order})
    rows = []
    for row in read_rows(EVALS / "questions.csv"):
        ranked = [pieces[i] | {"tokens": tokens[str(i)]} for i in orders[row["id"]]]
        rows.append(answer_row(row, ranked, how))
        print(row["id"], rows[-1]["answer_seconds"], flush=True)
    reached = [r["quote_reached"] for r in rows if r["quote_reached"] is not None]
    result = {
        "start": f"{label}-{how_word}",
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": answer.VERSION,
        "order": label,
        "how": how_word,
        "totals": totals(rows) | {"quote_reached": f"{sum(reached)}/{len(reached)}"},
        "rows": rows,
    }
    path = RESULTS / f"phase-5-answers-{label}-{how_word}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    # Several HOW words in one call run one after the other, because the chat server takes one question at a time.
    for how_word in sys.argv[2:]:
        main(sys.argv[1], how_word)
