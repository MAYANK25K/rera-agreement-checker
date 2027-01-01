"""Tests for the count of what an option could win at most, on made-up pieces and answers.

pytest runs it. One test reads the saved result and checks it against today's known numbers.
"""

from evals.accuracy_room import FAR, best_place, room, whole_place
from evals.compare_rerank import RESULTS, read_json

ONE, TWO = "the promoter shall refund the money", "interest is paid within thirty days"
PIECES = {
    n: {"id": n, "doc": "act-2016", "page": 1, "text": text}
    for n, text in {1: "x", 2: ONE, 3: "y", 4: TWO, 5: "z"}.items()
}


def sources(*quotes):
    return [("act-2016", "1", quote.replace(" ", "")) for quote in quotes]


def test_a_label_with_two_quotes_needs_both_pieces():
    assert whole_place([1, 2, 3, 4], sources(ONE), PIECES) == 2
    assert whole_place([1, 2, 3, 4], sources(ONE, TWO), PIECES) == 4
    assert whole_place([1, 2, 3], sources(ONE, TWO), PIECES) == FAR


def test_a_pair_without_a_score_counts_in_our_favour():
    scores = {"1": 0.9, "2": 0.5, "3": 0.1}
    assert best_place([1, 2, 3, 5], scores, sources(ONE), PIECES) == 2
    assert best_place([1, 4, 5], scores, sources(TWO), PIECES) == 1
    assert best_place([1, 3], scores, sources(ONE), PIECES) > FAR


def test_only_wrong_answers_without_the_quote_can_be_won():
    marks = {1: (False, False), 2: (False, True), 3: (True, False), 4: (True, True)}
    today = {i: {"right": right, "sent": sent} for i, (right, sent) in marks.items()}
    out = room({1: 3, 2: 3, 3: 3, 4: 9}, today)
    assert out == {"whole_label_sent": 3, "could_win": [1], "could_lose": [4]}


def test_the_best_case_of_todays_list_is_todays_order_because_all_its_pairs_have_a_score():
    options = read_json(RESULTS / "accuracy-room.json")["options"]
    for pieces, reached in ((8, 50), (12, 55), (16, 56)):
        best = options[f"today, this reranker at best, {pieces} pieces"]
        assert best == options[f"today, {pieces} pieces"]
        assert best["whole_label_sent"] == reached
