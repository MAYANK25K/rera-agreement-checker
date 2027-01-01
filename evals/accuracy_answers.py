"""Answers the questions from a saved order of pieces, with today's prompts and checks.

Run by hand: uv run python -m evals.accuracy_answers NAME ORDER KEEP WORKERS PIECES [RERANK_URL|no] [SMALL].
ORDER is a file in evals/results/ (an order, or a first list without a reranker); the first KEEP pieces go
to the model. RERANK_URL turns the second search on: it is always today's search, so it needs the
database and Ollama. KEEP "12near" adds the neighbours of each of the 12 pieces. Each row is saved
when it is ready. evals/judge.py marks the file afterwards.
"""

import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from threading import Lock

from app import llm
from app.ask import searched_documents, searcher
from app.checked import prompt
from app.db import connect
from evals.accuracy_near import with_neighbours
from evals.accuracy_rerank import DAILY, order_of
from evals.check_labels import read_rows
from evals.compare_questions import TOKENS
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.run import EVALS, git
from evals.run_agent import PROMPTS, with_totals
from evals.run_f import answer_row

MADE_WITH = ("model", "prompt", "questions", "order", "keep", "second_search", "workers")


def setup(name, order, keep, workers, url):
    """What the file was made with. evals/accuracy_compare.py stops when the workers differ."""
    saved = read_json(RESULTS / order)
    if saved.get("limit"):
        raise SystemExit(f"{order} is a small trial, not a full order")
    return {
        "start": f"accuracy-{name}",
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": [prompt(p)[0] for p in PROMPTS],
        "questions": saved.get("questions", DAILY),
        "order": order,
        "keep": keep,
        "second_search": "today's search" if url else None,
        "workers": workers,
    }


def pieces_to_send(order, keep, by_id):
    """The first KEEP pieces, alone or glued to their neighbours."""
    found = order[: int(keep.removesuffix("near"))]
    return with_neighbours(found, by_id) if keep.endswith("near") else [by_id[i] for i in found]


def rows_to_keep(result, path):
    """The rows of a run that was stopped, when it was made in the same way. Nothing is asked twice."""
    saved = read_json(path) if path.exists() else {"rows": []}
    same = all(saved.get(k) == result[k] for k in MADE_WITH)
    return saved["rows"] if same else []


def answer_all(result, path, pieces, url, small=None):
    by_id, order = {p["id"]: p for p in searched_pieces(pieces)}, order_of(result["order"])
    tokens, rows, lock = read_json(TOKENS), rows_to_keep(result, path), Lock()
    done_before = {r["id"] for r in rows}
    chosen = [
        r for r in read_rows(EVALS / result["questions"])[:small] if r["id"] not in done_before
    ]
    workers = result["workers"]
    with connect() if url else nullcontext() as conn, ThreadPoolExecutor(workers) as pool:
        search = searcher(conn, searched_documents(), url) if url else None

        def one(row):
            sent = pieces_to_send(order[row["id"]], str(result["keep"]), by_id)
            done = answer_row(row, sent, search, tokens)
            with lock:
                rows.append(done)
                write_json(path, with_totals(result, rows))
                print(done["id"], done["status"], done["answer_seconds"], flush=True)

        list(pool.map(one, chosen))


def main(name, order, keep, workers, pieces, url="no", small=None):
    url = None if url == "no" else url
    path = RESULTS / f"accuracy-answers-{name}{'-small' if small else ''}.json"
    result = setup(name, order, keep if keep.endswith("near") else int(keep), int(workers), url)
    answer_all(result, path, pieces, url, small and int(small))
    print(read_json(path)["totals"])


if __name__ == "__main__":
    main(*sys.argv[1:])
