"""Tests for the keep rule of the accuracy round, on made-up judged answers.

pytest runs it. No server is needed. The rule was written before any run of the round.
"""

import pytest

from evals.accuracy_compare import score
from evals.trust_scores import OUTSIDE


def answers(marks, seconds=10, refused_outside=True, workers=4):
    """One file: one row per mark, and one question outside the documents, which comes last."""
    rows = [
        {"id": f"q-{n:03}", "group": "trick", "verdict": {"pass": mark}, "refused": False}
        | {"answer_seconds": seconds, "quote_reached": mark}
        for n, mark in enumerate(marks)
    ]
    last = {"id": "q-999", "group": OUTSIDE, "verdict": {"pass": True}, "quote_reached": None}
    rows.append(last | {"refused": refused_outside, "answer_seconds": seconds})
    return {"rows": rows, "workers": workers}


def marks(right):
    return [n < right for n in range(40)]


TODAY = answers(marks(20))


def keep(new, *others):
    return score(TODAY, {"new": new} | dict(enumerate(others)))["ways"]["new"]


def test_five_clean_wins_are_kept_and_four_can_be_luck():
    assert keep(answers(marks(25)))["keep"]
    four = keep(answers(marks(24)))
    assert not four["keep"] and four["not_worse"]


def test_more_tries_make_the_luck_check_harder():
    other = answers([n < 15 or n >= 35 for n in range(40)])
    alone = score(TODAY, {"new": answers(marks(25))})["luck_best"]
    both = score(TODAY, {"new": answers(marks(25)), "other": other})["luck_best"]
    assert both > alone


def test_a_gain_is_not_kept_when_it_is_slow_or_answers_outside_questions():
    assert not keep(answers(marks(30), seconds=21))["keep"]
    guessed = keep(answers(marks(30), refused_outside=False))
    assert not guessed["keep"] and not guessed["not_worse"]


def test_a_missing_question_or_other_workers_stop_the_comparison():
    short = answers(marks(25))
    short["rows"].pop()
    for new in (short, answers(marks(25), workers=1)):
        with pytest.raises(SystemExit):
            score(TODAY, {"new": new})
