"""Tests the judge parts that need no model: counting by group and the rule on who may judge.

pytest runs it. A model that marks its own answers is too kind to them,
so the judge must stop when it is the same model.
"""

import json

import pytest

from evals import judge


def test_right_answers_are_counted_per_group():
    rows = [
        {"group": "hinglish", "verdict": {"pass": True}},
        {"group": "hinglish", "verdict": {"pass": False}},
        {"group": "trick", "verdict": {"pass": False}},
    ]
    assert judge.by_group(rows) == {"hinglish": "1/2", "trick": "0/1"}


def test_a_model_may_not_judge_its_own_answers(tmp_path, monkeypatch):
    file = tmp_path / "result.json"
    file.write_text(json.dumps({"model": "same.gguf", "rows": [], "totals": {}}), encoding="utf-8")
    monkeypatch.setattr(judge.llm, "model_name", lambda: "same.gguf")
    with pytest.raises(SystemExit, match="must not judge"):
        judge.main(file)


def test_the_reason_comes_before_the_verdict():
    schema = judge.FORM["json_schema"]["schema"]
    assert list(schema["properties"]) == ["reason", "pass"]


def test_a_refusal_fails_without_the_model_when_the_documents_have_the_answer(monkeypatch):
    monkeypatch.setattr(judge, "ask", lambda *_: {"reason": "asked the model", "pass": True})
    row = {
        "group": "exact number",
        "question": "Fee?",
        "answer": "I did not find this.",
        "refused": True,
    }
    assert judge.verdict(row, "Rs 10,000")["pass"] is False
    # Some trick questions are answered rightly by a refusal, so the model must read those.
    for group in ("trick", "not in the documents"):
        assert judge.verdict(row | {"group": group}, "Not in the documents")["pass"] is True
