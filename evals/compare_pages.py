"""Scores the search on page pictures: is a page of the label among the first 5 pages?

Run by hand: uv run python -m evals.compare_pages PIECES. It reads phase-10-pages.json and compares it
with the first 5 different pages of today's order (meaning search and reranker, saved in phase 6).
No model runs here.
"""

import sys

from evals.compare_late import against_today
from evals.compare_links import label_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.metrics import label_sources
from evals.question_scores import best_by_luck, changes

FIRST = 5


def pages_of(order, by_id):
    """The different pages of a list of pieces, in order. A piece can run over a page end."""
    found = [(by_id[i]["doc"], by_id[i][end]) for i in order for end in ("page", "last_page")]
    return list(dict.fromkeys(found))


def has_label_page(found, row):
    wanted = {(doc, int(page)) for doc, page, _ in label_sources(row)}
    return bool(wanted & {tuple(page) for page in found[:FIRST]})


def compare(seen, rows, by_id):
    """rows: (question row, today's order, scores), as compare_links.label_rows gives them."""
    questions = [row for row, _, _ in rows]
    today = [has_label_page(pages_of(order, by_id), row) for row, order, _ in rows]
    mine = [has_label_page(seen[row["id"]], row) for row in questions]
    luck = best_by_luck([changes(mine, today)])
    return {
        "questions": len(rows),
        "luck_best": luck,
        "today": sum(today),
        "page_images": sum(mine),
    } | against_today(mine, today, questions, luck)


if __name__ == "__main__":
    pieces = {p["id"]: p for p in searched_pieces(sys.argv[1])}
    saved = read_json(RESULTS / "phase-10-pages.json")
    if saved["pages"] < saved["of"]:
        raise SystemExit(f"only {saved['pages']} of {saved['of']} pages were read")
    result = compare({r["id"]: r["found"] for r in saved["rows"]}, label_rows(), pieces)
    write_json(RESULTS / "phase-10-pages-scores.json", result)
    print(result)
