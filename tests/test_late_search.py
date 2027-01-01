"""Tests for the late interaction experiment: the order of the pieces, and when a way counts as better.

pytest runs it. Made-up scores and lists, so no model is loaded.
"""

from evals.compare_late import compare
from evals.late_search import first_pieces


def test_best_score_first_and_a_tie_keeps_the_text_order():
    assert first_pieces([0.1, 0.9, 0.5, 0.9], [11, 12, 13, 14], 3) == [12, 14, 13]


def lists(good):
    """Ten questions. Piece 1 holds the label quote of each; `good` of the new lists contain it."""
    quote = "the promoter shall refund the money within thirty days"
    by_id = {
        n: {"id": n, "doc": "act-2016", "page": 1, "text": quote if n == 1 else "x"} for n in (1, 2)
    }
    rows = [
        {"id": n, "group": "trick", "doc": "act-2016", "page": "1", "quote": quote, "doc_2": ""}
        | {"page_2": "", "quote_2": ""}
        for n in range(10)
    ]
    new = {n: [1] if n < good else [2] for n in range(10)}
    return {"today": {n: [2] for n in range(10)}, "alone": new}, rows, by_id


def test_many_wins_count_and_one_win_can_be_luck():
    clear, single = compare(*lists(9))["ways"]["alone"], compare(*lists(1))["ways"]["alone"]
    assert (clear["net"], clear["more_than_luck"]) == (9, True)
    assert (single["won"], single["more_than_luck"]) == ([0], False)
