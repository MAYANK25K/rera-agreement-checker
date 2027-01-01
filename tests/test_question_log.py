"""Tests the id, the log line, the trace and the time limit of POST /ask.

pytest runs it with the fakes of tests/fake_question.py. The log says what happened and how long it
took, but never holds the question or the answer, because a user may write a name into a question.
"""

import logging
import time

import pytest

from app import feedback, llm, question
from tests.fake_question import WORDS, client, model_says, parts, proof, send  # noqa: F401 - parts is used by pytest


def log_lines(caplog, start):
    return [r.getMessage() for r in caplog.records if r.getMessage().startswith(start)]


def test_reply_header_log_line_and_trace_have_the_same_new_id(monkeypatch, caplog):
    model_says(monkeypatch, "45 days [2].", proof(), "45 days [2].", proof())
    with caplog.at_level(logging.INFO):
        first, second = send(), send()
    given = first.json()["id"]
    assert given == first.headers["x-request-id"] != second.json()["id"]
    (line, _) = log_lines(caplog, "ask ")
    assert f"id={given} status=200 " in line and "result=answered quotes=1" in line
    steps = log_lines(caplog, f"trace id={given} ")
    assert "step=search searches=1 clauses=2" in steps[0]
    assert "step=model prompt_tokens=1 completion_tokens=2 result=replied" in steps[1]


def test_the_log_never_holds_the_question_the_answer_or_a_quote(monkeypatch, caplog):
    model_says(monkeypatch, "Ravi gets it in 45 days [2].", proof())
    with caplog.at_level(logging.DEBUG):
        assert send("Ravi Sample ka refund?").status_code == 200
    assert log_lines(caplog, "ask ")
    assert not any(words in caplog.text for words in ("Ravi", "refund", "45 days", WORDS))


@pytest.mark.parametrize(("words", "on", "status"), [(" ", True, 400), ("Refund?", False, 503)])
def test_a_refused_question_has_an_id_too(monkeypatch, caplog, words, on, status):
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: on)
    with caplog.at_level(logging.INFO):
        reply = send(words)
    assert reply.json()["id"] == reply.headers["x-request-id"]
    assert f"id={reply.json()['id']} status={status} " in log_lines(caplog, "ask ")[0]


def test_the_kind_of_an_error_stands_beside_the_id(monkeypatch, caplog):
    monkeypatch.setattr(question, "ask", lambda *_: 1 / 0)
    with caplog.at_level(logging.INFO):
        reply = send()
    assert reply.status_code == 500
    (line,) = log_lines(caplog, f"ask id={reply.json()['id']}")
    assert "problem=ZeroDivisionError" in line


def test_only_a_given_answer_can_get_a_vote(monkeypatch, tmp_path):
    monkeypatch.setattr(feedback, "FILE", tmp_path / "votes.csv")
    model_says(monkeypatch, "45 days [2].", proof())
    given, refused = send("Ravi ka refund?").json()["id"], send(" ").json()["id"]
    votes = [client.post("/feedback", json={"id": i, "up": True}) for i in (given, refused)]
    assert [vote.status_code for vote in votes] == [200, 409]
    assert "Ravi" not in feedback.FILE.read_text(encoding="utf-8")


def test_an_answer_that_takes_too_long_is_given_up(monkeypatch):
    monkeypatch.setattr(question, "ANSWER_SECONDS", 0.05)
    monkeypatch.setattr(question, "ask", lambda *_: time.sleep(1))
    start = time.monotonic()
    reply = send()
    assert time.monotonic() - start < 0.9
    assert reply.status_code == 504
    assert "too long" in reply.json()["detail"]
