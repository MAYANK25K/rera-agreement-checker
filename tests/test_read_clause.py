"""Tests the model step: it reads only what code calls "not sure", and code checks what it says.

pytest runs it with a fake model, so no server is needed. The worst mistake is "matches" for a
changed clause, so most tests try to get a wrong "matches" through.
"""

import json

import pytest
from test_check import labels

from app import check, llm, model_limits, read_clause
from evals.safety_cases import FORM

LETTER = ("brings to the notice of the Promoter", "tells the Promoter in a letter about")
PROOF = "tells the Promoter in a letter about any structural defect"


def rows(old="", new="", use_model=True):
    text = {n: page.replace(old, new) if old else page for n, page in FORM.items()}
    return {row["clause"]: row for row in check.check_pages(text, use_model)}


@pytest.fixture
def model(monkeypatch):
    """A fake model that gives the same reply each time and keeps what it was asked."""
    asked = []

    def start(label, quote=PROOF, **more):
        replies = more.get("replies") or [{"reason": "Same.", "quote": quote, "label": label}]

        def chat(talk, **_):
            asked.append(talk)
            reply = replies[min(len(asked), len(replies)) - 1]
            text = reply if isinstance(reply, str) else json.dumps(reply)
            return text, {"prompt_tokens": 1, "completion_tokens": 1}

        monkeypatch.setattr(read_clause, "chat", chat)
        return asked

    return start


def test_other_words_for_the_rule_can_become_matches(model):
    asked = model("matches")
    row = rows(*LETTER)["defects"]
    assert (row["label"], row["page"], row["quote"]) == ("matches", 2, PROOF)
    assert row["reason"].startswith(read_clause.BY_MODEL)
    # One question for each part of the rule: the five years, and the free repair.
    assert len(asked) == 2


def test_model_is_not_asked_when_code_decides(model):
    asked = model("matches")
    assert rows()["defects"]["label"] == "matches"
    assert rows("five years", "two years")["defects"]["label"] == "differs"
    assert asked == []


def test_made_up_quote_gets_one_more_try_and_then_stays_not_sure(model):
    asked = model("matches", quote="tells the Promoter by phone about any structural defect")
    row = rows(*LETTER)["defects"]
    assert row["label"] == "not sure"
    assert len(asked) == 4
    assert "not word for word" in asked[1][-1]["content"]


def test_second_try_can_give_a_real_quote(model):
    good = {"reason": "Same.", "quote": PROOF, "label": "matches"}
    model("", replies=["{cut off", good])
    assert rows(*LETTER)["defects"]["label"] == "matches"


@pytest.mark.parametrize(
    ("clause", "old", "new", "quote"),
    [
        # The email is a part of the rule, and it is nowhere.
        (
            "missed payments",
            " and mail at the e-mail address",
            "",
            "Promoter shall give notice of fifteen days",
        ),
        # The time is counted from something else.
        (
            "conveyance",
            "issue of the occupancy certificate",
            "sanction of the plan",
            "within three months from the date of sanction",
        ),
    ],
)
def test_matches_needs_every_number_and_part_seen_by_code(model, clause, old, new, quote):
    model("matches", quote=quote)
    assert rows(old, new)[clause]["label"] == "not sure"


def test_model_may_say_that_a_change_differs(model):
    quote = "This does not cover lifts and pumps."
    model("differs", quote=quote)
    row = rows("at his own cost.", f"at his own cost. {quote}")["defects"]
    assert (row["label"], row["quote"], row["page"]) == ("differs", quote, 2)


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
    asked = model("matches")
    assert rows(old, new)[clause]["label"] == "not sure"
    assert asked == []


def test_a_model_that_stops_changes_nothing(monkeypatch):
    def broken(*_, **__):
        raise RuntimeError("the model server did not answer")

    monkeypatch.setattr(read_clause, "chat", broken)
    assert rows(*LETTER) == rows(*LETTER, use_model=False)


def test_without_a_server_the_result_is_that_of_code(monkeypatch):
    monkeypatch.setattr(llm, "LLM_URL", "http://127.0.0.1:9/v1")
    file = "evals/agreements/made/made-09.pdf"
    assert check.check_agreement(file, use_model=True) == check.check_agreement(file, False)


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


def test_matches_may_not_rest_on_the_sentence_of_another_rule(model):
    asked = model("matches", quote="Promoter shall give notice of fifteen days in writing")
    assert rows("at his\nown option", "if he so wishes")["missed payments"]["label"] == "not sure"
    assert "about another rule" in asked[1][-1]["content"]


def test_model_may_not_say_matches_where_code_has_no_number(model):
    model("matches", quote="situated on the basement floor of the tower")
    row = rows("at Basement", "on the basement floor of the tower")["parking"]
    assert row["label"] == "not sure"


def test_official_wording_comes_from_sentences_that_code_calls_fine():
    parts = check.PARTS
    assert "workmanship" in model_limits.official_words(parts["defects"][0])
    assert "registration of the Society" not in model_limits.official_words(parts["conveyance"][0])
    assert model_limits.official_words(parts["parking"][2]) == ""


def test_code_only_is_still_the_same():
    assert labels(*LETTER)["defects"] == "not sure"
