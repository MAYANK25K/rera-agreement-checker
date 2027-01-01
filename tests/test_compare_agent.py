"""Tests for the agent experiment: the keep rule and the counts, on made-up answers.

pytest runs it. No server is needed.
"""

import pytest

from evals.compare_agent import verdict
from evals.run_agent import questions, with_totals

IDS = [row["id"] for row in questions()]


def answers(marks, seconds):
    return {
        "rows": [
            {"id": IDS[n], "group": "two documents", "verdict": {"pass": mark}, "refused": False}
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


@pytest.mark.parametrize("stopped", ["checked", "agent", "both"])
def test_a_file_of_a_stopped_run_is_not_scored(stopped):
    # A stopped run leaves a shorter file that looks normal, and its gap would be counted on fewer.
    short = answers([True] * 9, 10)
    old, new = (OLD if stopped == "agent" else short), (OLD if stopped == "checked" else short)
    with pytest.raises(SystemExit, match="6 of 15 questions are missing"):
        verdict(old, new)


def test_cut_off_replies_are_counted_and_rows_are_in_order():
    rows = answers([True, False], 3)["rows"]
    result = with_totals({}, rows[::-1])
    assert result["totals"]["cut_off_replies"] == 2
    assert [r["id"] for r in result["rows"]] == IDS[:2]


def test_only_the_group_two_documents_is_asked():
    assert len(questions()) == 15
    assert len(questions(3)) == 3
