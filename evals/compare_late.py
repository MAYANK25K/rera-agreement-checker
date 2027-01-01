"""Scores a new first search against today's: is the whole label quote in its 50 pieces more often?

Run by hand: uv run python -m evals.compare_late PIECES FOUND. FOUND is a file with 50 piece ids per
question, such as phase-10-late.json. Two ways: the new list alone, and joined with today's list by
place. Only a way that beats today's 50 by more than luck goes to the reranker. No model runs here.
"""

import sys
from pathlib import Path

from app.search import RERANK_POOL, join_lists
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.metrics import bootstrap_gap, label_sources, quotes_reached
from evals.question_pools import POOLS
from evals.question_scores import best_by_luck, changes, net_by_group
from evals.run import EVALS

KS = (5, 8, 20, RERANK_POOL)


def reached(found, sources, by_id, k=RERANK_POOL):
    return quotes_reached([by_id[i] for i in found[:k]], sources)


def against_today(mine, today, rows, luck):
    diff = changes(mine, today)
    gap = bootstrap_gap([int(m) for m in mine], [int(m) for m in today])
    return {
        "gap": gap,
        "net": sum(diff),
        "won": [r["id"] for r, d in zip(rows, diff, strict=True) if d > 0],
        "lost": [r["id"] for r, d in zip(rows, diff, strict=True) if d < 0],
        "net_by_group": net_by_group(diff, [r["group"] for r in rows]),
        "more_than_luck": gap[0] > 0 and sum(diff) > luck,
    }


def compare(lists, rows, by_id):
    """lists: {way: {question id: piece ids}}, with "today" among them. The rule looks at the 50."""
    marks = {
        w: {k: [reached(found[r["id"]], label_sources(r), by_id, k) for r in rows] for k in KS}
        for w, found in lists.items()
    }
    today, new = marks["today"], [w for w in marks if w != "today"]
    luck = {k: best_by_luck([changes(marks[w][k], today[k]) for w in new]) for k in KS}
    ways = {w: {"reached": {k: sum(marks[w][k]) for k in KS}} for w in marks}
    for w in new:
        ways[w] |= against_today(marks[w][RERANK_POOL], today[RERANK_POOL], rows, luck[RERANK_POOL])
        # Only to look at, not part of the rule: the first 8 pieces when no reranker follows.
        ways[w]["first_8_without_reranker"] = against_today(marks[w][8], today[8], rows, luck[8])
    return {"questions": len(rows), "luck_best": luck, "ways": ways}


def main(pieces_file, found_file):
    by_id = {p["id"]: p for p in searched_pieces(pieces_file)}
    rows = [r for r in read_rows(EVALS / "questions.csv") if label_sources(r)]
    today = {r["id"]: r["pools"]["baseline"] for r in read_json(POOLS)["rows"]}
    new = {r["id"]: r["found"] for r in read_json(found_file)["rows"]}
    joined = {i: join_lists([today[i], new[i]])[:RERANK_POOL] for i in today}
    result = {"found": Path(found_file).name} | compare(
        {"today": today, "alone": new, "joined": joined}, rows, by_id
    )
    write_json(RESULTS / f"{Path(found_file).stem}-scores.json", result)
    print(result)


if __name__ == "__main__":
    main(*sys.argv[1:])
