"""Puts the reranker on top of a saved first list, and scores orders by the whole label in the first 8.

Run by hand: uv run python -m evals.accuracy_rerank run NAME LISTS READS PIECES URL [SMALL], then
score PIECES TODAY NEW [NEW ...], each given like LISTS. LISTS is a file in evals/results/ with 50 piece ids per question, or
two joined with "+". READS is what the reranker reads: question or rewrite. An order is a result file
accuracy-order-NAME.json. Only "run" needs the reranker server, and nothing needs the database.
"""

import sys
import time
from pathlib import Path

from app.rerank import rerank, server_scorer
from app.search import RERANK_POOL, join_lists
from evals.check_labels import read_rows
from evals.compare_late import against_today, reached
from evals.compare_questions import model_outputs
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.metrics import label_sources
from evals.question_scores import MAIN_K, best_by_luck, changes
from evals.run import EVALS

DAILY = "questions.csv"
KS = (5, MAIN_K, 12, 16)


def order_of(name):
    """{question id: piece ids} of a saved order, or of a first list that no reranker has read."""
    return {r["id"]: r.get("order") or r["found"] for r in read_json(RESULTS / name)["rows"]}


def first_lists(names):
    """One saved list, or two joined by place and cut to 50, as evals/compare_late.py joins them."""
    lists = [order_of(name) for name in names.split("+")]
    return {i: join_lists([found[i] for found in lists])[:RERANK_POOL] for i in lists[0]}


def texts_to_read(reads, rows, questions=DAILY):
    """What the reranker reads per question. A rewrite that was cut off gives way to the question."""
    asked = {r["id"]: r["question"] for r in rows}
    if reads == "question":
        return asked
    if reads != "rewrite":
        raise SystemExit("READS must be question or rewrite")
    own_file = RESULTS / f"accuracy-texts-{Path(questions).stem}.json"
    saved = model_outputs() if questions == DAILY else model_outputs(own_file)
    if asked.keys() - saved.keys():
        raise SystemExit("some questions have no saved rewrite (evals/make_texts.py)")
    return {i: (saved[i]["rewrite"] or {}).get("question", own) for i, own in asked.items()}


def rerank_lists(lists, texts, by_id, scorer):
    rows = []
    for i, found in lists.items():
        start = time.perf_counter()
        ordered = rerank(texts[i], [by_id[n] for n in found], scorer)
        seconds = round(time.perf_counter() - start, 2)
        rows.append({"id": i, "order": [p["id"] for p in ordered], "seconds": seconds})
        print(i, seconds, flush=True)
    return rows


def run(name, lists, reads, pieces, url, small=None):
    by_id = {p["id"]: p for p in searched_pieces(pieces)}
    found = dict(list(first_lists(lists).items())[: small and int(small)])
    questions = read_json(RESULTS / lists.split("+")[0]).get("questions", DAILY)
    texts = texts_to_read(reads, read_rows(EVALS / questions), questions)
    about = {"lists": lists, "reads": reads, "questions": questions, "limit": small}
    rows = rerank_lists(found, texts, by_id, server_scorer(url))
    write_json(
        RESULTS / f"accuracy-order-{name}{'-small' if small else ''}.json", about | {"rows": rows}
    )


def compare(orders, rows, by_id):
    """orders: {name: order}, today's first. Step S of the rule looks at the first 8 pieces."""
    marks = {
        name: {k: [reached(order[r["id"]], label_sources(r), by_id, k) for r in rows] for k in KS}
        for name, order in orders.items()
    }
    today, *new = marks
    base = marks[today][MAIN_K]
    luck = best_by_luck([changes(marks[name][MAIN_K], base) for name in new])
    ways = {name: {"reached": {k: sum(marks[name][k]) for k in KS}} for name in marks}
    for name in new:
        ways[name] |= against_today(marks[name][MAIN_K], base, rows, luck)
    return {"questions": len(rows), "pieces_of_the_rule": MAIN_K, "luck_best": luck, "ways": ways}


def score(pieces, *names):
    by_id = {p["id"]: p for p in searched_pieces(pieces)}
    questions = read_json(RESULTS / names[0]).get("questions", DAILY)
    rows = [r for r in read_rows(EVALS / questions) if label_sources(r)]
    result = compare({name: first_lists(name) for name in names}, rows, by_id)
    write_json(RESULTS / f"accuracy-orders-{Path(questions).stem}-scores.json", result)
    for name, way in result["ways"].items():
        print(name, way["reached"], way.get("gap"), way.get("net"), way.get("more_than_luck"))
    print("luck reaches", result["luck_best"])


if __name__ == "__main__":
    {"run": run, "score": score}[sys.argv[1]](*sys.argv[2:])
