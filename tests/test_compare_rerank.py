"""Tests for gaps(), the luck check between two ordered lists (no model, no database)."""

from evals.compare_rerank import gaps


def scores(rr, reached_at_3):
    return {"rr": rr, "reached": {3: reached_at_3}}


def test_a_side_that_is_better_on_every_question_has_a_gap_range_above_zero():
    mine = {f"q{n}": scores(1.0, True) for n in range(10)}
    base = {f"q{n}": scores(0.5, False) for n in range(10)}
    out = gaps(mine, base, ks=(3,))
    assert out["mrr_gap"] == (0.5, 0.5)
    assert out["reached_gap"][3] == (1.0, 1.0)


def test_two_equal_sides_have_a_range_that_holds_zero():
    side = {f"q{n}": scores(0.25 * (n % 4), n % 2 == 0) for n in range(20)}
    low, high = gaps(side, side, ks=(3,))["mrr_gap"]
    assert low == 0 == high
