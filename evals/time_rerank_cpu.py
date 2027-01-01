"""Times two ways to order the pieces on the processor: seconds per question.

Run by hand, with nothing else running: uv run --group rerank python -m evals.time_rerank_cpu rerank|late [QUESTIONS]
"rerank" is today's reranker on the saved 50 pieces. "late" is LateOn over every piece of the saved lists, without a reranker.
It needs the database, but no server and no graphics card. Results: phase-11-cpu-rerank.json and -late.json.
"""

# RULE, written before the first time was measured. Fast enough: a median of at most 5 seconds and no
# question over 10. Without a graphics card we take the reranker when it is fast enough. If not, LateOn
# when it is, and when its loss against the reranker can be luck (the likely range holds 0). If neither,
# the questions stay off. Known before this rule: whole label in the first 8 for 47 of 98 with LateOn,
# 50 with the reranker (phase 10). Nothing is taken from this file without a run on the same questions.
import statistics
import sys
from time import perf_counter as clock

from app.db import connect
from app.rerank import cross_encoder_scorer, rerank
from evals.check_labels import read_rows
from evals.compare_rerank import EVALS, POOL_FILE, RESULTS, read_json, write_json
from evals.rerank_failures import load_pieces

MODELS = {"rerank": "Qwen/Qwen3-Reranker-0.6B", "late": "lightonai/LateOn"}
# The lengths of phase 10, because the model card's 300 and 32 would cut our longest pieces.
LONGEST_PIECE, LONGEST_QUESTION = 1024, 64
MEDIAN_SECONDS, SLOWEST_SECONDS, STOP_AFTER = 5, 10, 600


def summary(rows):
    """The first question is left out of the numbers, because it also pays for the warm-up."""
    seconds = [row["seconds"] for row in rows[1:]]
    if not seconds:
        return {"median": None, "slowest": None, "fast_enough": None}
    median, slowest = statistics.median(seconds), max(seconds)
    fast = median <= MEDIAN_SECONDS and slowest <= SLOWEST_SECONDS
    return {"median": round(median, 1), "slowest": round(slowest, 1), "fast_enough": fast}


def late_scorer(name, texts):
    """Scores all pieces for a question. Their vectors are made once, as the app would store them."""
    from sentence_transformers import MultiVectorEncoder

    model = MultiVectorEncoder(name, device="cpu")
    model[0].document_length, model[0].query_length = LONGEST_PIECE, LONGEST_QUESTION
    stored = model.encode_document(texts, batch_size=8)
    return lambda question, _: model.similarity(model.encode_query([question]), stored)[0].tolist()


def measure(jobs, scorer, out, model):
    """No new question starts after STOP_AFTER seconds. Each time is saved at once."""
    rows, begin = [], clock()
    for name, question, pieces in jobs:
        start = clock()
        if start - begin > STOP_AFTER:
            break
        rerank(question, pieces, scorer)
        rows.append({"id": name, "seconds": round(clock() - start, 1)})
        write_json(out, {"model": model, "device": "cpu", **summary(rows), "rows": rows})
        print(rows[-1], flush=True)


def load_jobs(count, every_piece=False):
    """Questions spread over the whole list, so that they are not all of one kind."""
    saved = read_json(POOL_FILE)["rows"]
    chosen = saved[:: max(1, len(saved) // count)][:count]
    questions = {r["id"]: r["question"] for r in read_rows(EVALS / "questions.csv")}
    with connect() as conn:
        pieces = load_pieces(conn, {i for row in saved for i in row["found"]})
    return [
        (r["id"], questions[r["id"]], list(pieces.values()) if every_piece else pool)
        for r in chosen
        for pool in [[pieces[i] for i in r["found"]]]
    ]


def main(way, count=6):
    jobs = load_jobs(int(count), every_piece=way == "late")
    name = MODELS[way]
    if way == "late":
        scorer = late_scorer(name, [piece["text"] for piece in jobs[0][2]])
    else:
        scorer = cross_encoder_scorer(name)
    measure(jobs, scorer, RESULTS / f"phase-11-cpu-{way}.json", name)


if __name__ == "__main__":
    main(*sys.argv[1:])
