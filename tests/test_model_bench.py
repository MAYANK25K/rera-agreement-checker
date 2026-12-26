"""Tests the scoring of the model benchmark without a model.

pytest runs it on the laptop and on GitHub. A scoring mistake would make us choose
the wrong model, so each check must pass a right answer and fail a wrong one.
"""

import json

import pytest

from evals import model_bench


def fake_reply(monkeypatch, **message):
    monkeypatch.setattr(
        model_bench, "chat", lambda *args, **kwargs: {"choices": [{"message": message}]}
    )


@pytest.mark.parametrize(("years", "passes"), [(5, True), (2, False)])
def test_json_needs_the_right_number(monkeypatch, years, passes):
    want = {"topic": "defects", "number": 5, "unit": "years"}
    fake_reply(monkeypatch, content=json.dumps(want | {"number": years}))
    assert model_bench.json_passes({"text": "", "want": want})[0] is passes


@pytest.mark.parametrize(("number", "passes"), [(38, True), (39, False)])
def test_tool_call_needs_the_right_order(monkeypatch, number, passes):
    call = {"name": "open_order", "arguments": json.dumps({"number": number, "year": 2022})}
    fake_reply(monkeypatch, tool_calls=[{"function": call}])
    case = {"ask": "", "name": "open_order", "args": {"number": 38, "year": 2022}}
    assert model_bench.tool_passes(case)[0] is passes


@pytest.mark.parametrize(
    ("answer", "passes"), [("Five years [5].", True), ("Five years [6].", False)]
)
def test_question_needs_the_right_source(monkeypatch, answer, passes):
    fake_reply(monkeypatch, content=answer)
    case = {"ask": "", "must": ["five"], "source": 5}
    assert model_bench.question_passes(case)[0] is passes
