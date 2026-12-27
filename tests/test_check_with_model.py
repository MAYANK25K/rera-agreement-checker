"""Tests how the check with the model step is compared with code alone.

pytest runs it without a server. The rule for keeping the step is tested, because it was fixed
before the first run and must not bend after the result.
"""

import pytest

from evals import check_with_model as c


def scores(right, worst, made_worst=0):
    totals = {"totals": {"right": f"{right}/47", "worst_mistakes": worst}}
    return {"public": totals, "made": {"totals": {"right": "0/72", "worst_mistakes": made_worst}}}


@pytest.mark.parametrize(
    ("model", "kept"),
    [
        (scores(29, 0), True),
        (scores(28, 0), False),
        (scores(40, 1), False),
        (scores(40, 0, made_worst=1), False),
    ],
)
def test_rule_for_keeping_the_model_step(model, kept):
    assert c.keep(scores(28, 0), model) is kept


def test_cut_off_replies_are_counted_apart():
    steps = [
        {"reply": {"label": "matches"}, "problem": "", "prompt_tokens": 900},
        {"reply": None, "problem": "The form was cut off."},
        {"reply": None, "problem": c.STOPPED},
        {"reply": {"label": "matches"}, "problem": "The quote is not word for word."},
    ]
    found = c.replies(steps)
    assert (found["replies"], found["cut_off"], found["server_stopped"]) == (4, 1, 1)
    assert (found["quote_not_real"], found["longest_prompt_tokens"]) == (1, 900)
