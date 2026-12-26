"""Tests the search scores that every later phase is compared with.

pytest runs it. The numbers are worked out by hand in the comments, so a wrong
formula cannot hide behind a result that only looks reasonable.
"""

import pytest

from evals.metrics import mrr, recall_at_k


def test_recall_counts_only_the_first_k_places():
    # Two right pieces, "b" and "d". Only "b" is in the first three places.
    assert recall_at_k(["a", "b", "c", "d"], {"b", "d"}, 3) == 0.5
    assert recall_at_k(["a", "b", "c", "d"], {"b", "d"}, 4) == 1.0


def test_recall_is_zero_when_nothing_right_is_found():
    assert recall_at_k(["a", "b"], {"z"}, 5) == 0.0


def test_recall_needs_something_to_find():
    # A question outside the documents has no right piece. It must be left out, not scored.
    with pytest.raises(ValueError):
        recall_at_k(["a"], set(), 5)


def test_mrr_takes_the_mean_of_one_over_the_first_right_place():
    # First right piece at place 1, place 2, and never: (1 + 1/2 + 0) / 3 = 0.5
    runs = [(["a", "b"], {"a"}), (["a", "b"], {"b"}), (["a", "b"], {"z"})]
    assert mrr(runs) == pytest.approx(0.5)


def test_mrr_looks_only_at_the_first_right_piece():
    # A second right piece later in the list does not raise the score.
    assert mrr([(["x", "a", "b"], {"a", "b"})]) == 0.5


def test_mrr_of_no_runs_is_an_error():
    with pytest.raises(ValueError):
        mrr([])
