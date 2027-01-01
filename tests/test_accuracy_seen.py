"""Tests for the count of test questions that the training has met, on made-up rows.

pytest runs it. No model is needed.
"""

from evals.accuracy_seen import PIECE, QUESTION, QUOTE, UNSEEN, count, seen

QUOTE_1 = "the promoter shall refund the money within thirty days"
QUOTE_2 = "the agent shall keep his accounts for five years"
BY_ID = {
    n: {"id": n, "doc": "act-2016", "page": 1, "text": t}
    for n, t in {1: QUOTE_1, 2: QUOTE_2}.items()
}


def row(question, quote):
    one = {"id": "f-01", "question": question, "doc": "act-2016", "page": "1", "quote": quote}
    return one | {"doc_2": "", "page_2": "", "quote_2": ""}


def training(question, quote, piece):
    return [{"question": question, "quote": quote, "piece": piece}]


def test_the_worst_kind_of_contact_is_named():
    test = row("when is my money paid back", QUOTE_1)
    other = "who signs the register of visitors"
    assert seen(test, training(other, QUOTE_1, 1), BY_ID) == QUOTE
    assert seen(test, training("When is my money paid back?", QUOTE_2, 2), BY_ID) == QUESTION
    assert seen(test, training(other, "something else on this piece here", 1), BY_ID) == PIECE
    assert seen(test, training(other, QUOTE_2, 2), BY_ID) == UNSEEN


def test_the_gain_is_counted_apart_for_each_kind_and_names_no_question():
    rows = [row("a", QUOTE_1), row("b", QUOTE_2) | {"id": "f-02"}]
    orders = {"base": {"f-01": [2], "f-02": [1]}, "trained": {"f-01": [1], "f-02": [1]}}
    out = count(rows, [PIECE, UNSEEN], orders, BY_ID)
    assert list(out[PIECE].values()) == [1, 0, 1]
    assert list(out[UNSEEN].values()) == [1, 0, 0]
    assert "f-01" not in str(out)
