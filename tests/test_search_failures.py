"""Tests for the helpers of the search failure checks: paper names, the half split and the limit.

The numbers are worked out by hand in the comments.
"""

import pytest

from evals.search_failures import paper_name, pick_limit, rates, split_halves


def test_a_paper_name_is_made_from_the_document_id():
    assert paper_name("order-38-2022") == "Order 38/2022"
    assert paper_name("circular-36-2021") == "Circular 36/2021"
    assert paper_name("order-04-2017") == "Order 4/2017"
    assert paper_name("act-2016") is None
    assert paper_name("faq-website") is None


def test_each_half_gets_every_second_row_of_a_kind_so_both_halves_hold_both_kinds():
    refuse = [{"id": f"r{n}"} for n in range(5)]
    answer = [{"id": f"a{n}"} for n in range(6)]
    first, second = split_halves(refuse, answer)
    assert [r["id"] for r in first[0]] == ["r0", "r2", "r4"]
    assert [r["id"] for r in second[0]] == ["r1", "r3"]
    assert len(first[1]) == len(second[1]) == 3


def test_rates_count_the_share_below_and_at_or_above_the_limit():
    # Limit 0.5. Refuse questions 0.3 and 0.6: one of two is below. Answer questions 0.5, 0.7, 0.4:
    # two of three are at or above.
    assert rates(0.5, [0.3, 0.6], [0.5, 0.7, 0.4]) == (0.5, pytest.approx(2 / 3))


def test_the_limit_is_the_one_with_the_best_mean_of_both_rates_and_ties_take_the_lowest():
    # Refuse scores 0.2 and 0.4. Answer scores 0.5 and 0.9.
    # Limit 0.5: refuse 1.0, answer 1.0, mean 1.0. Limits 0.9 and 0.4 are worse. Any limit in
    # (0.4, 0.5] is as good as 0.5, and the lowest candidate is 0.5 itself.
    assert pick_limit([0.2, 0.4], [0.5, 0.9]) == 0.5


def test_when_the_scores_overlap_the_limit_still_comes_from_the_scores():
    refuse, answer = [0.3, 0.7], [0.4, 0.6, 0.8]
    assert pick_limit(refuse, answer) in refuse + answer
