"""Shows what is wrong with the confident wrong answers, as far as code can see: the start of phase 7.

Run by hand: uv run python -m evals.quote_failures ANSWERS [PIECES]. ANSWERS is a judged answer file in
evals/results/, PIECES a file with the text of every piece; without it the database is read. No model.
The right answers are counted too: a check that finds as much in them would not tell right from wrong.
"""

import sys
from pathlib import Path

from app.db import connect
from app.replaced import load_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.quote_measures import answer_facts, count_answers
from evals.rerank_failures import load_pieces


def piece_texts(saved, source="db"):
    """The pieces that the answers were written from, keyed by id: from the database or from a file
    with the text of every piece, for a machine without the database."""
    if source != "db":
        return {p["id"]: p for p in read_json(source)}
    with connect() as conn:
        return load_pieces(conn, {t["id"] for r in saved["rows"] for t in r["texts"]})


def facts_of(saved, pieces, rows=None):
    """answer_facts for every row, with the texts that the model got for it."""
    rows = load_rows() if rows is None else rows
    return [answer_facts(r, [pieces[t["id"]] for t in r["texts"]], rows) for r in saved["rows"]]


def by_group(facts):
    groups = dict.fromkeys(f["group"] for f in facts)
    return {g: count_answers([f for f in facts if f["group"] == g]) for g in groups}


def reached(facts):
    """Did the whole label quote reach the model? A quote check cannot help where it did not."""
    names = {True: "whole label quote sent", False: "not sent", None: "no label quote"}
    return {name: sum(f["reached"] is key for f in facts) for key, name in names.items()}


def report(saved, pieces, rows=None):
    given = [f for f in facts_of(saved, pieces, rows) if not f["refused"]]
    wrong = [f for f in given if not f["right"]]
    right = [f for f in given if f["right"]]
    return {
        "confident_and_wrong": count_answers(wrong) | reached(wrong),
        "confident_and_right": count_answers(right) | reached(right),
        "wrong_by_group": by_group(wrong),
        "wrong_rows": wrong,
    }


def main(answers, source="db"):
    saved = read_json(answers)
    result = {"source": Path(answers).name} | report(saved, piece_texts(saved, source))
    write_json(RESULTS / "phase-7-failures.json", result)
    for key in ("confident_and_wrong", "confident_and_right"):
        print(key, result[key])


if __name__ == "__main__":
    main(*sys.argv[1:])
