"""Tests for the scores of a reranked list. The numbers are worked out by hand in the comments."""

import pytest

from evals.check_labels import squeeze
from evals.rerank_scores import question_scores, summarize

QUOTE = "the promoter shall not take more than ten percent"
SOURCES = [("d", "1", squeeze(QUOTE))]


def piece(n, text="other words"):
    return {"id": n, "doc": "d", "page": 1, "last_page": 1, "text": text, "tokens": 10}


def ranked_with_right_at(place, size=4):
    """Pieces 1..size; the one at `place` holds the quote."""
    return [piece(n, QUOTE if n == place else "other words") for n in range(1, size + 1)]


def test_a_right_piece_at_place_three_scores_a_third_a_half_and_reaches_from_three_pieces():
    # MRR counts 1 / 3. nDCG at 5: gain 1 / log2(4) = 0.5, best possible 1, so 0.5.
    # Pieces 1 and 2 do not hold the quote, so the quote is reached from K = 3 on, with 30 tokens.
    got = question_scores(ranked_with_right_at(3), SOURCES, ks=(1, 3))
    assert got["place"] == 3
    assert got["rr"] == pytest.approx(1 / 3)
    assert got["ndcg5"] == pytest.approx(0.5)
    assert got["hit5"] is True
    assert got["reached"] == {1: False, 3: True}
    assert got["tokens"] == {1: 10, 3: 30}


def test_a_question_with_no_right_piece_scores_zero_everywhere():
    got = question_scores(ranked_with_right_at(None), SOURCES, ks=(2,))
    assert got["place"] is None
    assert (got["rr"], got["ndcg5"], got["hit5"]) == (0.0, 0.0, False)
    assert got["reached"] == {2: False}


def test_the_summary_is_the_mean_of_the_questions_and_a_count_of_the_reached_ones():
    # Place 3 (rr 1/3, nDCG 0.5) and place 1 (rr 1, nDCG 1): means 0.6667 and 0.75.
    rows = [question_scores(ranked_with_right_at(place), SOURCES, ks=(1, 3)) for place in (3, 1)]
    out = summarize(rows, ks=(1, 3))
    assert out["mrr"] == pytest.approx(2 / 3)
    assert out["ndcg5"] == pytest.approx(0.75)
    assert out["hit5"] == 2
    assert out["reached"] == {1: 1, 3: 2}
    # Tokens: 10 for one piece, 30 for three pieces, in both questions.
    assert out["median_tokens"] == {1: 10, 3: 30}
