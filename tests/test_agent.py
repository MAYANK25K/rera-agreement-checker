"""Tests for the agent loop: when it searches again, what it keeps, and its limits.

pytest runs it. A fake model gives prepared plans in order, and a fake search gives numbered
clauses, so no server is needed.
"""

import json

import pytest

from app import checked
from evals import agent


def clause(n):
    return {
        "id": n,
        "doc": "act-2016",
        "page": 1,
        "text": f"The text of clause number {n} is here.",
    }


FOUND = {"question": [clause(1), clause(2), clause(3)], "rate": [clause(4), clause(1), clause(5)]}


def plan(keep, search=""):
    return {"missing": search, "keep": keep, "search": search}


@pytest.fixture
def model(monkeypatch):
    def start(*replies):
        waiting, asked = [r if isinstance(r, str) else json.dumps(r) for r in replies], []

        def chat(messages, **_):
            asked.append(messages)
            return waiting.pop(0), {"prompt_tokens": 10, "completion_tokens": 5}

        monkeypatch.setattr(checked, "chat", chat)
        return asked

    return start


def ids(clauses):
    return [c["id"] for c in clauses]


def test_enough_clauses_mean_no_second_search(model):
    asked = model(plan([2]))
    clauses, searches, steps = agent.collect("question", FOUND.__getitem__)
    assert (ids(clauses), searches, len(steps), len(asked)) == ([2, 1, 3], [], 1, 1)


def test_a_missing_part_is_searched_and_kept_clauses_stay(model):
    model(plan([2], "rate"), plan([1, 2]))
    clauses, searches, _ = agent.collect("question", FOUND.__getitem__)
    assert searches == ["rate"]
    assert ids(clauses) == [2, 4, 1]


def test_the_loop_has_a_limit(model):
    lines = iter("abcdef")
    model(*[plan([], next(lines)) for _ in range(agent.MOST_SEARCHES - 1)])
    searched = []
    agent.collect("question", lambda words: searched.append(words) or FOUND["rate"])
    assert len(searched) == agent.MOST_SEARCHES


def test_the_same_line_ends_the_loop(model):
    model(plan([1], "rate"), plan([4], "Rate."))
    assert agent.collect("question", FOUND.__getitem__)[1] == ["rate"]


def test_a_line_of_only_marks_ends_the_loop(model):
    model(plan([1], "?"))
    assert agent.collect("question", FOUND.__getitem__)[1] == []


def test_a_cut_off_plan_keeps_the_clauses_and_is_seen(model):
    model('{"missing": "the ra')
    clauses, _, steps = agent.collect("question", FOUND.__getitem__)
    assert ids(clauses) == [1, 2, 3]
    assert steps[0]["reply"] is None


def test_a_number_that_is_not_there_is_ignored(model):
    model(plan([9, 0, 3, 3]))
    assert ids(agent.collect("question", FOUND.__getitem__)[0]) == [3, 1, 2]


def test_the_answer_has_the_plans_and_the_proof_in_its_steps(model):
    proof = {"quotes": [{"clause": 1, "quote": clause(4)["text"]}], "clauses_fit": True}
    model(plan([1], "rate"), plan([2]), "It is four [1].", proof)
    result = agent.agent_answer("question", FOUND.__getitem__)
    assert result["status"] == "answered"
    assert result["searches"] == ["rate"]
    assert len(result["steps"]) == 3
