"""Tests the likely ranges of the main scores and the comparison of two sets of questions.

pytest runs it on made-up marks; the numbers are worked out by hand in the comments.
"""

from evals import score_ranges as sr


def test_a_share_comes_with_its_count_and_a_range_around_it():
    result = sr.share_range([1] * 76 + [0] * 34)
    assert result["count"] == "76/110"
    # 76 of 110 is 69.1 points; with 110 questions the range is roughly 8 points each way.
    low, high = result["range"]
    assert 59 < low < 69.1 < high < 78


def test_a_count_becomes_ones_and_zeros():
    assert sr.flags_from_count("3/5") == [1, 1, 1, 0, 0]


def test_two_different_sets_with_the_same_share_have_a_range_around_zero():
    low, high = sr.unpaired_gap([1, 0] * 50, [1, 0] * 25)
    assert low < 0 < high


def test_two_sets_that_never_overlap_have_no_range():
    assert sr.unpaired_gap([1] * 10, [0] * 20) == (1.0, 1.0)


def test_a_version_against_the_one_before_on_the_same_questions():
    old = [{"id": f"q-{n}", "verdict": {"pass": n < 5}, "refused": False} for n in range(10)]
    new = [{"id": f"q-{n}", "verdict": {"pass": n < 6}, "refused": False} for n in range(10)]
    result = sr.compare(old, new)
    assert result["right_gap"] == 1 and not result["right_proven"]
    assert result["confident_and_wrong_gap"] == -1
