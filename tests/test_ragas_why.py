"""Tests the script that shows the inside steps of Ragas: its claims and its verdict on each.

pytest runs it with stand-in metrics, so no model and no Ragas install is needed.
"""

import asyncio
import json
from types import SimpleNamespace as Obj

from evals import ragas_why as rw

ROW = {"question": "Q?", "answer": "A1. A2.", "facts": "F1", "contexts": ["c1", "c2"]}


def verdicts(*marks):
    return Obj(statements=[Obj(statement=s, reason="r", verdict=v) for s, v in marks])


class Faithful:
    async def _create_statements(self, question, answer):
        return ["A1", "A2"]

    async def _create_verdicts(self, statements, context):
        assert context == "c1\nc2"
        return verdicts(("A1", 1), ("A2", 0))


class Correct:
    async def _decompose_claims(self, text):
        return [] if text == "F1" else ["A1", "A2"]

    async def _verify_claims(self, claims, reference):
        return verdicts(("A1", 0), ("A2", 0))


def test_faithfulness_steps_list_each_statement_with_its_verdict():
    steps = asyncio.run(rw.faithfulness_steps(Faithful(), ROW))
    assert steps == [
        {"statement": "A1", "verdict": 1, "reason": "r"},
        {"statement": "A2", "verdict": 0, "reason": "r"},
    ]


def test_correctness_steps_check_both_ways_and_keep_an_empty_side():
    steps = asyncio.run(rw.correctness_steps(Correct(), ROW))
    assert [s["verdict"] for s in steps["answer claims against the facts"]] == [0, 0]
    assert steps["fact claims against the answer"] == []


class Broken:
    async def _create_statements(self, question, answer):
        raise ValueError("reply cut off")


def test_explain_saves_each_answer_and_keeps_a_broken_step_by_its_name(tmp_path):
    path = tmp_path / "why.json"
    path.write_text('{"q-0": {"saved": "before"}}', encoding="utf-8")
    rw.explain({"faithfulness": Broken(), "factual_correctness": Correct()}, {"q-1": ROW}, path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["q-0"] == {"saved": "before"}
    assert saved["q-1"]["faithfulness"] == {"error": "ValueError"}
    assert len(saved["q-1"]["factual correctness"]["answer claims against the facts"]) == 2


def said(statement, verdict):
    return {"statement": statement, "verdict": verdict, "reason": "r"}


def test_why_counts_name_the_unsupported_statements_that_are_about_the_form():
    steps = {
        "faithfulness": [
            said("You must apply sixty days before expiry.", 1),
            said("The rule is found in text [1].", 0),
            said("Rules-2017, page 107, states that an agent may apply.", 0),
            said("The provided information is not legal advice.", 0),
            said("A lawyer must confirm the legal requirements.", 0),
            said("The fee is ten thousand rupees.", 0),
        ],
        "factual correctness": {
            "answer claims against the facts": [said("Apply sixty days before.", 0)],
            "fact claims against the answer": [said("Sixty days.", 1)],
        },
    }
    counts = rw.why_counts(steps)
    assert counts["statements"] == 6 and counts["not_in_clauses"] == 5
    assert counts["not_in_clauses_about_form"] == 4
    assert counts["answer_claims_in_facts"] == 0 and counts["fact_claims_not_in_answer"] == 0
    assert counts["factual_correctness"] == 0.0


def test_why_counts_keep_a_broken_step_empty():
    broken = {"error": "IncompleteOutputException"}
    counts = rw.why_counts({"faithfulness": broken, "factual correctness": broken})
    assert counts["statements"] is None and counts["answer_claims_in_facts"] is None


def test_step_scores_follow_the_ragas_formulas():
    one, zero = {"verdict": 1}, {"verdict": 0}
    steps = {
        "faithfulness": [one, zero, zero, one],
        "factual correctness": {
            "answer claims against the facts": [one, zero],
            "fact claims against the answer": [one, zero, zero],
        },
    }
    # faithfulness 2 of 4; recall tp = 1 answer claim supported, fn = 2 fact claims not in it
    assert rw.step_scores(steps) == {"faithfulness": 0.5, "factual_correctness": 0.33}
    broken = {"error": "IncompleteOutputException"}
    assert rw.step_scores({"faithfulness": broken, "factual correctness": broken}) == {
        "faithfulness": None,
        "factual_correctness": None,
    }
