"""Tests for the reranker step. No model runs here: the scorer is a fake or a stub of the server.

The numbers are worked out by hand in the comments.
"""

import pytest

from app import rerank

PIECES = [{"id": 10, "text": "a"}, {"id": 11, "text": "b"}, {"id": 12, "text": "c"}]


def test_the_pieces_come_back_best_score_first_with_their_score():
    scores = {"a": 0.1, "b": 0.9, "c": 0.5}
    out = rerank.rerank("q", PIECES, lambda question, texts: [scores[t] for t in texts])
    assert [p["id"] for p in out] == [11, 12, 10]
    assert [p["rerank_score"] for p in out] == [0.9, 0.5, 0.1]


def test_equal_scores_keep_the_order_the_search_gave():
    out = rerank.rerank("q", PIECES, lambda q, texts: [0.5, 0.5, 0.5])
    assert [p["id"] for p in out] == [10, 11, 12]


def test_keep_cuts_the_list_and_the_input_pieces_are_not_changed():
    out = rerank.rerank("q", PIECES, lambda q, texts: [1, 3, 2], keep=2)
    assert [p["id"] for p in out] == [11, 12]
    assert "rerank_score" not in PIECES[0]


def test_no_pieces_means_no_call_to_the_scorer():
    def scorer(question, texts):
        raise AssertionError("must not be called")

    assert rerank.rerank("q", [], scorer) == []


def test_a_scorer_that_returns_the_wrong_number_of_scores_is_an_error():
    with pytest.raises(ValueError):
        rerank.rerank("q", PIECES, lambda q, texts: [1.0])


def test_the_server_scorer_sends_query_and_texts_and_puts_the_scores_back_in_input_order(
    monkeypatch,
):
    sent = {}

    def fake_post(url, body):
        sent.update(url=url, body=body)
        # The server sorts best first, so the order of the reply is not the order of the texts.
        return [{"index": 1, "score": 0.9}, {"index": 0, "score": 0.1}]

    monkeypatch.setattr(rerank, "post", fake_post)
    scores = rerank.server_scorer("http://x/v1/rerank")("the question", ["first", "second"])
    assert scores == [0.1, 0.9]
    assert sent["url"] == "http://x/v1/rerank"
    assert sent["body"] == {"query": "the question", "texts": ["first", "second"]}
