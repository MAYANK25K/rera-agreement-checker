"""Tests for the agent experiment: the keep rule and the counts, on made-up answers.

pytest runs it. No server is needed.
"""

from evals.compare_agent import verdict
from evals.run_agent import questions, with_totals


def answers(marks, seconds):
    return {
        "rows": [
            {"id": f"q-{n}", "group": "two documents", "verdict": {"pass": mark}, "refused": False}
            | {"answer_seconds": seconds, "searches": [], "quote_reached": mark}
            | {"steps": [{"reply": None}], "search_seconds": 0, "prompt_tokens": 9}
            for n, mark in enumerate(marks)
        ]
    }


OLD = answers([True] * 5 + [False] * 10, 10)


def test_a_clear_gain_in_fair_time_is_kept():
    assert verdict(OLD, answers([True] * 11 + [False] * 4, 20))["keep"]


def test_one_more_right_answer_can_be_luck():
    result = verdict(OLD, answers([True] * 6 + [False] * 9, 10))
    assert not result["keep"]
    assert result["rule"]["not more confident wrong"]


def test_a_gain_that_takes_too_long_is_not_kept():
    assert not verdict(OLD, answers([True] * 11 + [False] * 4, 21))["keep"]


def test_cut_off_replies_are_counted_and_rows_are_in_order():
    rows = answers([True, False], 3)["rows"]
    result = with_totals({}, rows[::-1])
    assert result["totals"]["cut_off_replies"] == 2
    assert [r["id"] for r in result["rows"]] == ["q-0", "q-1"]


def test_only_the_group_two_documents_is_asked():
    assert len(questions()) == 15
    assert len(questions(3)) == 3
