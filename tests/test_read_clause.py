"""Tests the model step: it reads only what code calls "not sure", and code checks what it says.

pytest runs it with a fake model, so no server is needed. The worst mistake is "matches" for a
changed clause, so the model can never turn a clause into "matches".
"""

import json
import time
from threading import Event

import pytest

from app import check, llm, model_limits, read_clause
from evals.safety_cases import FORM

LIFTS = ("at his own cost.", "at his own cost. This does not cover lifts and pumps.")
PROOF = "This does not cover lifts and pumps."


def rows(old="", new="", use_model=True):
    text = {n: page.replace(old, new) if old else page for n, page in FORM.items()}
    return {row["clause"]: row for row in check.check_pages(text, use_model)}


@pytest.fixture(autouse=True)
def server_is_on(monkeypatch):
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: True)


@pytest.fixture
def model(monkeypatch):
    """A fake model that gives the same reply each time and keeps what it was asked."""
    asked = []

    def start(label, quote=PROOF, **more):
        replies = more.get("replies") or [
            {"reason": "An exception.", "quote": quote, "label": label}
        ]

        def chat(talk, **_):
            asked.append(talk)
            reply = replies[min(len(asked), len(replies)) - 1]
            text = reply if isinstance(reply, str) else json.dumps(reply)
            return text, {"prompt_tokens": 1, "completion_tokens": 1}

        monkeypatch.setattr(read_clause, "chat", chat)
        return asked

    return start


def test_model_may_say_that_a_change_differs(model):
    asked = model("differs")
    row = rows(*LIFTS)["defects"]
    assert (row["label"], row["page"], row["quote"]) == ("differs", 2, PROOF)
    assert row["reason"].startswith(read_clause.BY_MODEL)
    # One question for each part of the rule: the five years, and the free repair.
    assert len(asked) == 2


def test_model_can_never_make_a_clause_match(model):
    # It did so for two changed clauses in evals/results/phase-9-with-model-*-run.json.
    asked = model("matches")
    assert rows(*LIFTS) == rows(*LIFTS, use_model=False)
    assert asked


def test_model_is_not_asked_when_code_decides(model):
    asked = model("matches")
    assert rows()["defects"]["label"] == "matches"
    assert rows("five years", "two years")["defects"]["label"] == "differs"
    assert asked == []


def test_made_up_quote_gets_one_more_try_and_then_stays_not_sure(model):
    asked = model("differs", quote="This clause does not cover the lifts.")
    row = rows(*LIFTS)["defects"]
    assert row["label"] == "not sure"
    assert len(asked) == 4
    assert "not word for word" in asked[1][-1]["content"]


def test_second_try_can_give_a_real_quote(model):
    good = {"reason": "An exception.", "quote": PROOF, "label": "differs"}
    model("", replies=["{cut off", good])
    assert rows(*LIFTS)["defects"]["label"] == "differs"


@pytest.mark.parametrize(
    ("clause", "old", "new"),
    [
        # Doubts about a number: code could not read it, or there are two of them.
        ("defects", "five years", "five (2) years"),
        ("carpet area", "forty-five days", "forty-five days or 90 days"),
        ("force majeure", "or any other", "act of God or any other"),
        ("amenities", "A.) Description", "The facilities are indicative.\nA.) Description"),
        ("conveyance", "issue of the occupancy certificate", "registration of the society"),
    ],
)
def test_clauses_that_stay_with_code(model, clause, old, new):
    asked = model("differs")
    assert rows(old, new)[clause]["label"] == "not sure"
    assert asked == []


def test_a_model_that_stops_changes_nothing(monkeypatch):
    def broken(*_, **__):
        raise RuntimeError("the model server did not answer")

    monkeypatch.setattr(read_clause, "chat", broken)
    assert rows(*LIFTS) == rows(*LIFTS, use_model=False)


def test_a_slow_model_is_not_waited_for(monkeypatch):
    # The user gets the result of code after a fixed time, also when the server hangs.
    go_on = Event()
    monkeypatch.setattr(check, "MODEL_SECONDS", 0.2)
    monkeypatch.setattr(read_clause, "chat", lambda *_, **__: go_on.wait(5))
    steps, start = [], time.monotonic()
    pages = {n: page.replace(*LIFTS) for n, page in FORM.items()}
    found = check.check_pages(pages, use_model=True, steps=steps)
    assert time.monotonic() - start < 3
    assert found == check.check_pages(pages)
    assert {"clause": "defects", "reply": None, "problem": read_clause.STOPPED} in steps
    go_on.set()


def test_an_unread_page_keeps_not_sure_with_the_model_on(model):
    """Review B1: the model step judged the parts again and lost the rule for unread pages."""
    asked = model("differs")
    pages = {1: "A short letter. " * 9, 2: ""}
    assert {row["label"] for row in check.check_pages(pages, use_model=True)} == {"not sure"}
    assert asked == []


def test_clauses_never_go_to_another_model(monkeypatch, model):
    asked = model("differs")
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: False)
    assert rows(*LIFTS) == rows(*LIFTS, use_model=False)
    assert asked == []


def test_long_passages_never_fill_the_room_of_the_model():
    sentence = {"text": "The structural defect is repaired. " * 40, "next": ""}
    part = check.PARTS["defects"][0]
    assert model_limits.passages([sentence] * 50, part, "defects") == ([], [])
    other = {"text": "A defect in the title of the land. " * 40, "next": ""}
    about, more = model_limits.passages([other], check.PARTS["defects"][1], "defects")
    assert (about, more) == ([], [other])


def test_model_sees_the_other_rules_of_the_clause(model):
    # With one rule alone it called the notice of 15 days an addition, and so "differs".
    asked = model("not sure")
    rows("at his\nown option", "if he so wishes")
    assert "15 days of written notice" in asked[0][0]["content"]


def test_official_wording_comes_from_sentences_that_code_calls_fine():
    parts = check.PARTS
    assert "workmanship" in model_limits.official_words(parts["defects"][0])
    assert "registration of the Society" not in model_limits.official_words(parts["conveyance"][0])
    assert model_limits.official_words(parts["parking"][2]) == ""


@pytest.mark.parametrize("reply", ["[]", "7", '{"label": "differs"}', '{"label": null}'])
def test_a_reply_of_another_shape_keeps_the_result_of_code(model, reply):
    model("differs", replies=[reply])
    assert rows(*LIFTS) == rows(*LIFTS, use_model=False)


def test_a_clause_cancelled_by_its_number_is_not_judged_again(model):
    asked = model("matches")
    pages = FORM | {3: "30. Clause 7.4 shall not apply. More words."}
    found = {row["clause"]: row["label"] for row in check.check_pages(pages, use_model=True)}
    assert found["defects"] == "not sure"
    assert asked == []
