"""Tests how we measure whether the judge agrees with the labeller, and the likely range of a score.

pytest runs it. The numbers are worked out by hand in the comments. The kappa example is the one
on the scikit-learn and Wikipedia pages (50 items), so a wrong formula cannot pass.
"""

import pytest

from evals.agreement import cohen_kappa, table
from evals.metrics import likely_range


def marks(both_pass, a_only, b_only, both_fail):
    """Two lists of marks with the given counts of each pair."""
    pairs = (
        [(True, True)] * both_pass
        + [(True, False)] * a_only
        + [(False, True)] * b_only
        + [(False, False)] * both_fail
    )
    return [a for a, _ in pairs], [b for _, b in pairs]


def test_kappa_of_the_worked_example():
    # Seen agreement (20 + 15) / 50 = 0.7. A passes 25 of 50, B passes 30 of 50.
    # Chance agreement 0.5 * 0.6 + 0.5 * 0.4 = 0.5. Kappa (0.7 - 0.5) / (1 - 0.5) = 0.4.
    assert cohen_kappa(*marks(20, 5, 10, 15)) == pytest.approx(0.4)


def test_full_agreement_is_one():
    assert cohen_kappa(*marks(7, 0, 0, 3)) == pytest.approx(1.0)


def test_a_judge_that_passes_everything_agrees_often_but_kappa_is_zero():
    # The labeller passes 71 of 100. A judge that always says pass agrees on 71,
    # but chance alone gives 0.71 * 1 + 0.29 * 0 = 0.71, so kappa is 0.
    labeller, judge = marks(71, 0, 29, 0)
    assert sum(a == b for a, b in zip(labeller, judge, strict=True)) == 71
    assert cohen_kappa(labeller, judge) == pytest.approx(0.0)


def test_kappa_is_an_error_when_every_mark_is_the_same():
    # Chance agreement is 1, so the formula divides by zero.
    with pytest.raises(ValueError):
        cohen_kappa([True, True], [True, True])
    with pytest.raises(ValueError):
        cohen_kappa([True], [True, False])


def test_table_counts_each_pair_and_names_the_ones_let_through():
    labeller, judge = marks(2, 1, 1, 1)
    ids = ["q-1", "q-2", "q-3", "q-4", "q-5"]
    assert table(ids, labeller, judge) == {
        "both_pass": 2,
        "both_fail": 1,
        "judge_too_strict": ["q-3"],
        "judge_let_through": ["q-4"],
    }


def test_likely_range_of_the_same_value_everywhere_is_that_value():
    assert likely_range([1, 1, 1], lambda d: sum(d) / len(d)) == (1.0, 1.0)


def test_likely_range_of_a_half_share_holds_one_half():
    low, high = likely_range([1, 0] * 50, lambda d: sum(d) / len(d))
    # 100 coin-like items: the 95 in 100 range of the share is roughly 0.40 to 0.60.
    assert 0.35 < low < 0.5 < high < 0.65


def test_likely_range_needs_items():
    with pytest.raises(ValueError):
        likely_range([], len)
