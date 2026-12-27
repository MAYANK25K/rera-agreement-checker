"""Runs starting point C, the winner of phase 4, and saves every answer with its time.

Run by hand: uv run python -m evals.run_c. It needs the chat server, Ollama and the database with
vectors (uv run python -m app.db). C = clause pieces in PostgreSQL, meaning search, the best pieces up
to 1,500 tokens (about what B sent), and "I did not find this" without any call to the model when no
piece is close enough (the limit of phase 4). It never opens evals/hidden. evals/judge.py marks it.
"""

import json
import time
from datetime import datetime

from app import answer, llm
from app.db import connect
from app.search import NOT_FOUND_BELOW, POOL, meaning_search, nothing_fits, question_vector
from evals.check_labels import read_rows
from evals.metrics import fill_budget, label_sources, quotes_reached
from evals.run import EVALS, ask, documents, git, totals

BUDGET = 1500


def refusal(row, seconds):
    """The row of a question that was stopped by the limit: no prompt, no answer tokens."""
    return {"id": row["id"], "group": row["group"], "question": row["question"]} | {
        "answer": answer.NOT_FOUND,
        "refused": True,
        "search_seconds": round(seconds, 2),
        "answer_seconds": 0.0,
        "prompt_tokens": 0,
        "answer_tokens": 0,
    }


def answer_one(row, found, seconds, ask_fn=ask, budget=BUDGET):
    """found: pieces with their tokens, best first. Returns the row that is saved."""
    gated = nothing_fits(found)
    texts = fill_budget(found, budget)
    saved = refusal(row, seconds) if gated else ask_fn(row, texts, seconds)
    sources = label_sources(row)
    return saved | {
        "gated": gated,
        "found": [piece["id"] for piece in found],
        "quote_reached": quotes_reached(texts, sources) if sources else None,
        "texts": [{k: p[k] for k in ("id", "doc", "page", "tokens")} for p in texts],
    }


def build_result(rows, docs):
    reached = [r["quote_reached"] for r in rows if r["quote_reached"] is not None]
    return {
        "start": "c",
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": answer.VERSION,
        "embed_model": llm.EMBED_MODEL,
        "documents": docs,
        "budget_tokens": BUDGET,
        "not_found_below": NOT_FOUND_BELOW,
        "totals": totals(rows)
        | {
            "quote_reached": f"{sum(reached)}/{len(reached)}",
            "gated": sum(r["gated"] for r in rows),
        },
        "rows": rows,
    }


def main():
    conn, docs = connect(), list(documents())
    rows = []
    for row in read_rows(EVALS / "questions.csv"):
        start = time.time()
        found = meaning_search(conn, question_vector(row["question"]), docs, POOL)
        seconds = time.time() - start
        found = [piece | {"tokens": llm.count_tokens(piece["text"])} for piece in found]
        rows.append(answer_one(row, found, seconds))
        print(row["id"], rows[-1]["answer_seconds"], rows[-1]["gated"], flush=True)
    result = build_result(rows, docs)
    path = EVALS / "results" / "phase-4-c.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    main()
