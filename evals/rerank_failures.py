"""Shows the questions whose right piece is in the first 40 pieces but not in the first 5.

Run by hand: uv run python -m evals.rerank_failures. It needs only the database, no model: the
lists of piece ids come from evals/results/phase-4-c.json (meaning search, 40 pieces per question).
These are the questions a reranker can still win, because the right piece is in the list it would
read. It never opens evals/hidden. The brief says top 50; our lists hold 40 (app.search.POOL).
"""

import json
from collections import Counter
from pathlib import Path

from app.db import connect
from app.search import POOL, TOP
from evals.check_labels import read_rows
from evals.metrics import is_right, label_sources, quotes_reached

EVALS = Path(__file__).parent
IN_TOP = "in the top 5"
LATER = "in the pool, not in the top 5"
LOST = "not in the pool"


def first_right_place(ranked, sources):
    """The place (counted from 1) of the first right piece, or None when no piece is right."""
    return next((n for n, p in enumerate(ranked, 1) if is_right(p, sources)), None)


def place_class(place):
    if place is None or place > POOL:
        return LOST
    return IN_TOP if place <= TOP else LATER


def summarize_places(rows):
    """rows: id, group, place. Counts per class, and the ids a reranker could still win."""
    classes = [(r, place_class(r["place"])) for r in rows]
    return {
        "counts": dict(Counter(c for _, c in classes)),
        "missed_by_five": [r["id"] for r, c in classes if c == LATER],
    }


def load_pieces(conn, ids):
    """The pieces with these ids, as dicts keyed by id."""
    sql = "SELECT id, doc, clause, page, last_page, text FROM pieces WHERE id = ANY(%s)"
    columns = ("id", "doc", "clause", "page", "last_page", "text")
    return {r[0]: dict(zip(columns, r, strict=True)) for r in conn.execute(sql, (list(ids),))}


def question_rows(saved, questions, pieces):
    """One row per question that has a source: the ranked pieces and where the first right one is."""
    out = []
    for row in saved["rows"]:
        sources = label_sources(questions[row["id"]])
        if not sources:
            continue
        ranked = [pieces[i] for i in row["found"] if i in pieces]
        out.append(
            {"id": row["id"], "group": row["group"], "place": first_right_place(ranked, sources)}
            | {"whole_in_5": quotes_reached(ranked[:TOP], sources)}
            | {"whole_in_pool": quotes_reached(ranked[:POOL], sources)}
        )
    return out


def by_group(rows):
    groups = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r)
    return {g: summarize_places(part)["counts"] for g, part in groups.items()}


def main():
    saved = json.loads((EVALS / "results" / "phase-4-c.json").read_text(encoding="utf-8"))
    questions = {r["id"]: r for r in read_rows(EVALS / "questions.csv")}
    ids = {i for row in saved["rows"] for i in row["found"]}
    with connect() as conn:
        pieces = load_pieces(conn, ids)
    rows = question_rows(saved, questions, pieces)
    result = {
        "source": "phase-4-c.json (meaning search, 40 pieces per question)",
        "questions_with_a_source": len(rows),
        **summarize_places(rows),
        "by_group": by_group(rows),
        "whole_quote": {
            "top_5": sum(r["whole_in_5"] for r in rows),
            "pool": sum(r["whole_in_pool"] for r in rows),
        },
        "rows": rows,
    }
    path = EVALS / "results" / "phase-5-failures.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
