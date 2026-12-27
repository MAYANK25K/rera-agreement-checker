"""Tests for the phase 6 failure table: counts per group, and pairs that ask the same thing.

The rows are made up here, in the shape of a judged answer file, so no model or database is needed.
"""

from evals.question_failures import group_table, pair_rows


def row(qid, group, reached, ok):
    return {"id": qid, "group": group, "quote_reached": reached, "verdict": {"pass": ok}}


def test_group_table_counts_reached_and_right():
    rows = [
        row("q-1", "hinglish", True, True),
        row("q-2", "hinglish", False, False),
        row("q-3", "not in the documents", None, True),
    ]
    table = group_table(rows)
    assert table["hinglish"] == {"questions": 2, "with_label": 2, "reached": 1, "right": 1}
    # A question without a label has no quote to reach, but it can still be right.
    assert table["not in the documents"] == {
        "questions": 1,
        "with_label": 0,
        "reached": 0,
        "right": 1,
    }


def test_pair_rows_put_both_wordings_side_by_side():
    rows = [row("q-101", "sources disagree", True, True), row("q-102", "hinglish", False, False)]
    pairs = pair_rows(rows, [("q-101", "q-102")])
    assert pairs == [
        {"first": "q-101", "first_reached": True, "first_right": True}
        | {"second": "q-102", "second_reached": False, "second_right": False}
    ]
