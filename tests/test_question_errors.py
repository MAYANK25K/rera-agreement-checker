"""Tests POST /ask when something is wrong: a bad question, or a part of the app that is down.

pytest runs it with the fakes of tests/fake_question.py. The user always reads a clear message, and
the text of a question never goes into the log.
"""

import json
import logging
from contextlib import nullcontext

import psycopg
import pytest

from app import ask, llm, question, upload
from tests.fake_question import Rules, client, model_says, parts, proof, send  # noqa: F401 - parts is used by pytest


@pytest.mark.parametrize(
    ("body", "status", "words"),
    [
        (b"", 400, "write your question"),
        (b"[1]", 400, "write your question"),
        (b'{"question": 5}', 400, "write your question"),
        (b'{"question": "  "}', 400, "write your question"),
        (json.dumps({"question": "x" * 501}).encode(), 413, "500 letters"),
        (b"x" * 10_000, 413, "500 letters"),
    ],
)
def test_a_bad_question_gets_a_clear_message(body, status, words):
    reply = client.post("/ask", content=body)
    assert reply.status_code == status
    assert words in reply.json()["detail"]


def test_the_longest_question_may_be_in_any_script(monkeypatch):
    model_says(monkeypatch, "45 days.", proof())
    assert send("घ" * 500).status_code == 200


def fail(error):
    def broken(*_, **__):
        raise error

    return broken


def test_another_model_or_none_gives_no_answer(monkeypatch):
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: False)
    monkeypatch.setattr(question, "connect", fail(AssertionError("asked too late")))
    reply = send()
    assert reply.status_code == 503
    assert "language model" in reply.json()["detail"]


@pytest.mark.parametrize("connect", [fail(psycopg.OperationalError("down")), None])
def test_no_database_or_an_empty_one_is_not_called_not_found(monkeypatch, connect):
    monkeypatch.setattr(question, "connect", connect or (lambda: nullcontext(Rules(loaded=False))))
    reply = send()
    assert reply.status_code == 503
    assert "rules" in reply.json()["detail"]


def test_half_stored_rules_count_as_none(monkeypatch):
    """docker compose up stores the rules while the app runs. An answer from a half of them would
    be an untrue "I did not find this", so the question to the database is about every piece."""
    asked = []
    monkeypatch.setattr(Rules, "execute", lambda self, query: asked.append(query) or self)
    monkeypatch.setattr(question, "connect", lambda: nullcontext(Rules(loaded=None)))
    assert send().status_code == 503
    assert asked == ["SELECT bool_and(embedding IS NOT NULL) FROM pieces"]


@pytest.mark.parametrize("part", ["question_vector", "rerank", "checked_answer"])
def test_a_server_that_does_not_reply_gives_a_friendly_error(monkeypatch, part):
    monkeypatch.setattr(ask, part, fail(RuntimeError("the model server did not answer")))
    reply = send()
    assert reply.status_code == 503
    assert "did not reply" in reply.json()["detail"]


@pytest.mark.parametrize("error", [ValueError, RuntimeError, psycopg.OperationalError])
def test_a_failed_question_never_shows_or_logs_the_text(monkeypatch, caplog, error):
    monkeypatch.setattr(ask, "checked_answer", fail(error("Flat 12 of a buyer")))
    with caplog.at_level(logging.DEBUG):
        reply = send("Flat 12 ka refund?")
    assert reply.status_code in (500, 503)
    assert "Flat 12" not in reply.text + caplog.text
    assert error.__name__ in caplog.text


def test_too_many_questions_in_a_minute_are_refused(monkeypatch):
    monkeypatch.setitem(upload.SETTINGS, "QUESTIONS_PER_MINUTE", 2)
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: False)
    # An empty question costs nothing, so it does not count.
    assert [send(" ").status_code for _ in range(3)] == [400, 400, 400]
    assert [send().status_code for _ in range(3)] == [503, 503, 429]
    assert 0 < int(send().headers["retry-after"]) <= 61
    assert "questions" in send().json()["detail"]
    assert not upload.recent  # the checks of agreements have their own count
