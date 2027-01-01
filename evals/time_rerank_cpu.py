"""Times today's reranker on the processor: seconds per question for the saved 50 pieces.

Run by hand, with nothing else running: uv run --group rerank python -m evals.time_rerank_cpu [QUESTIONS]
It needs the database for the texts, but no server and no graphics card. RULE, written before the
first number: fast enough means a median of at most 5 seconds and no question over 10 seconds.
No new question starts after 10 minutes. Each time is saved at once in phase-11-rerank-cpu.json.
"""

import statistics
import sys
from time import perf_counter as clock

from app.db import connect
from app.rerank import cross_encoder_scorer, rerank
from evals.check_labels import read_rows
from evals.compare_rerank import EVALS, POOL_FILE, RESULTS, read_json, write_json
from evals.rerank_failures import load_pieces

MODEL = "Qwen/Qwen3-Reranker-0.6B"
OUT = RESULTS / "phase-11-rerank-cpu.json"
MEDIAN_SECONDS, SLOWEST_SECONDS, STOP_AFTER = 5, 10, 600


def summary(rows):
    """The first question is left out of the numbers, because it also pays for the warm-up."""
    seconds = [row["seconds"] for row in rows[1:]]
    if not seconds:
        return {"median": None, "slowest": None, "fast_enough": None}
    median, slowest = statistics.median(seconds), max(seconds)
    fast = median <= MEDIAN_SECONDS and slowest <= SLOWEST_SECONDS
    return {"median": round(median, 1), "slowest": round(slowest, 1), "fast_enough": fast}


def measure(jobs, scorer):
    rows, begin = [], clock()
    for name, question, pieces in jobs:
        start = clock()
        if start - begin > STOP_AFTER:
            break
        rerank(question, pieces, scorer)
        rows.append({"id": name, "seconds": round(clock() - start, 1)})
        write_json(OUT, {"model": MODEL, "device": "cpu", **summary(rows), "rows": rows})
        print(rows[-1], flush=True)


def load_jobs(count):
    """Questions spread over the whole list, so that they are not all of one kind."""
    saved = read_json(POOL_FILE)["rows"]
    chosen = saved[:: max(1, len(saved) // count)][:count]
    questions = {r["id"]: r["question"] for r in read_rows(EVALS / "questions.csv")}
    with connect() as conn:
        pieces = load_pieces(conn, {i for row in chosen for i in row["found"]})
    return [(r["id"], questions[r["id"]], [pieces[i] for i in r["found"]]) for r in chosen]


if __name__ == "__main__":
    measure(load_jobs(int(sys.argv[1]) if len(sys.argv) > 1 else 6), cross_encoder_scorer(MODEL))
