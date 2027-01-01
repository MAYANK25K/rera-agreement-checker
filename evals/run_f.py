"""Answers every daily question in the fixed form of phase 7 and saves the answers for the judge.

Run by hand: uv run python -m evals.run_f START NAME WORKERS PIECES|db [RERANK_URL]. START is a saved
answer file; each question gets its 8 pieces from there. NAME goes into phase-7-answers-NAME.json.
RERANK_URL turns the second search on (database, Ollama); rows of START whose clauses fitted are then
kept, so only the search differs. Never opens evals/hidden.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path

from app import llm
from app.ask import searcher
from app.checked import checked_answer, prompt
from app.db import connect
from evals.check_labels import read_rows
from evals.compare_questions import TOKENS
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.metrics import label_sources, quotes_reached
from evals.quote_failures import piece_texts
from evals.run import EVALS, documents, git, totals


def answer_row(row, texts, search, tokens):
    start = time.time()
    return saved_row(row, checked_answer(row["question"], texts, search), start, tokens)


def saved_row(row, result, start, tokens):
    """What is kept of one answer. evals/run_agent.py saves its answers in the same shape."""
    sent, steps, sources = result["clauses"], result["steps"], label_sources(row)
    return {
        "id": row["id"],
        "group": row["group"],
        "question": row["question"],
        "answer": result["answer"],
        "refused": result["status"] != "answered",
        "status": result["status"],
        # The time of the second search is inside answer_seconds.
        "search_seconds": 0.0,
        "answer_seconds": round(time.time() - start, 1),
        "prompt_tokens": sum(s["prompt_tokens"] for s in steps),
        "answer_tokens": sum(s["completion_tokens"] for s in steps),
        "texts": [
            {k: p[k] for k in ("id", "doc", "page")} | {"tokens": tokens[str(p["id"])]}
            for p in sent
        ],
        "noted": [],  # no old-rule marks since phase 6 removed them
        "quote_reached": quotes_reached(sent, sources) if sources else None,
        "searches": result["searches"],
        "problems": result["problems"],
        "steps": steps,
    }


def fitted(saved_row):
    """True when the first form of a saved row would not start a second search."""
    if "steps" not in saved_row:
        return False
    reply = saved_row["steps"][0]["reply"]
    return reply is None or (reply["clauses_fit"] and not reply["not_found"])


def answer_all(start, workers, source, url):
    """The rows in the order of questions.csv, and how many were taken over from START."""
    saved, tokens = {r["id"]: r for r in start["rows"]}, read_json(TOKENS)
    kept = {i: r for i, r in saved.items() if url and fitted(r)}
    pieces = piece_texts(start, source)
    with connect() if url else nullcontext() as conn, ThreadPoolExecutor(workers) as pool:
        # The default search since phase 5 (meaning, 50 pieces, reranker keeps 8), as in the app.
        search = searcher(conn, list(documents()), url) if url else None

        def one(row):
            texts = [pieces[t["id"]] for t in saved[row["id"]]["texts"]]
            return kept.get(row["id"]) or answer_row(row, texts, search, tokens)

        return list(pool.map(one, read_rows(EVALS / "questions.csv"))), len(kept)


def main(start_file, name, workers, source, url=None):
    rows, taken = answer_all(read_json(start_file), int(workers), source, url)
    reached = [r["quote_reached"] for r in rows if r["quote_reached"] is not None]
    result = {
        "start": f"phase-7-{name}",
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": [prompt(n)[0] for n in ("answer", "proof", "quote_again", "search_again")],
        "pieces_from": Path(start_file).name,
        "second_search": bool(url),
        "rows_taken_over": taken,
        "workers": int(workers),
        "totals": totals(rows) | {"quote_reached": f"{sum(reached)}/{len(reached)}"},
        "rows": rows,
    }
    write_json(RESULTS / f"phase-7-answers-{name}.json", result)
    print(result["totals"], "taken over:", taken)


if __name__ == "__main__":
    main(*sys.argv[1:])
