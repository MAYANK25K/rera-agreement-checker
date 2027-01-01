"""Tests POST /ask: the answer, the quotes with page and link, and the status that the page gets.

pytest runs it with the fakes of tests/fake_question.py. The saved answers of phase 7 show that the
page gets the same answer and quotes that were scored.
"""

import json
from pathlib import Path

from app import answer_page, llm
from app.answer_form import LAWYER
from tests.fake_question import WORDS, model_says, parts, proof, send  # noqa: F401 - parts is used by pytest

SAVED = Path("evals/results/phase-7-answers-search.json")


def test_an_answer_comes_with_its_quotes_pages_and_links(monkeypatch):
    model_says(monkeypatch, f"45 days [2].\n\n{LAWYER}", proof())
    reply = send().json()
    assert (reply["status"], reply["answer"]) == ("answered", "45 days [2].")
    (quote,) = reply["quotes"]
    assert (quote["number"], quote["quote"], quote["pages"]) == (2, WORDS, "99 to 100")
    assert quote["doc_title"] == "Maharashtra RERA Rules 2017 with the first model agreement"
    assert quote["doc_link"].startswith("https://")
    assert reply["also_named"] == []
    assert reply["answered_by"] == f"{llm.ANSWER_MODEL}, prompt answer-1"


def test_a_text_named_without_a_quote_is_listed_apart(monkeypatch):
    # [9] is no text that the model got, so there is nothing to show for it.
    model_says(monkeypatch, "45 days [2], see also [1], [1] and [9].", proof())
    (named,) = send().json()["also_named"]
    assert (named["number"], named["pages"], named["quote"]) == (1, "14", "")


def test_a_wrong_clause_number_is_put_right(monkeypatch):
    model_says(monkeypatch, "45 days.", proof(number=1))
    assert [q["number"] for q in send().json()["quotes"]] == [2]


def test_not_found_has_no_quotes(monkeypatch):
    model_says(monkeypatch, "I did not find this.", '{"search": ""}')
    reply = send().json()
    assert (reply["status"], reply["answer"]) == ("not found", "I did not find this.")
    assert reply["quotes"] == reply["also_named"] == []


def test_an_answer_without_proof_is_not_shown(monkeypatch):
    bad = proof(quote="these words stand in no rule at all")
    again = json.dumps(json.loads(bad) | {"answer": "90 days", "not_found": False})
    model_says(monkeypatch, "90 days", bad, again)
    reply = send()
    assert reply.json()["status"] == "not sure"
    assert "90 days" not in reply.text and reply.json()["quotes"] == []


def test_the_page_gets_the_answers_that_were_scored():
    rows = json.loads(SAVED.read_text(encoding="utf-8"))["rows"]
    answered = [row for row in rows if row["status"] == "answered"]
    assert answered
    for row in answered:
        form = answer_page.last_form(row["steps"])
        assert row["answer"].startswith(answer_page.only_answer(form)), row["id"]
        assert form["quotes"]
        assert all(f'"{quote["quote"]}"' in row["answer"] for quote in form["quotes"]), row["id"]
