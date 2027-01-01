"""Tests the limits of the web API, the id of each request, and what the log line holds.

pytest runs it, with the made agreements in evals/agreements/made/. No server is started.
"""

import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import check_file, llm, main, upload
from evals.make_attacks import empty_pdf

PDF = Path("evals/agreements/made/made-05.pdf").read_bytes()
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def fresh_start(monkeypatch):
    """No old requests, and nothing listens there, so no test uses a model that runs here."""
    upload.recent.clear()
    monkeypatch.setattr(llm, "LLM_URL", "http://127.0.0.1:9/v1")


def send(data=PDF):
    return client.post("/check", content=data)


def test_too_many_pages_are_refused(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "MAX_PAGES", 3)
    reply = send()
    assert reply.status_code == 413
    assert "3 pages" in reply.json()["detail"]


def test_a_pdf_without_text_is_refused_with_a_clear_message():
    reply = send(empty_pdf(2))
    assert reply.status_code == 422
    assert "no text" in reply.json()["detail"]


def test_a_check_that_takes_too_long_is_stopped(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "MAX_SECONDS", 0.01)
    reply = send()
    assert reply.status_code == 504
    assert "too long" in reply.json()["detail"]
    # The next check works, so the stopped one does not hold the place.
    monkeypatch.setitem(main.SETTINGS, "MAX_SECONDS", 30)
    assert send().status_code == 200


def test_too_many_requests_in_a_minute_are_refused(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "CHECKS_PER_MINUTE", 2)
    # A refused file does not count, or ten of them would block every user.
    assert [send(b"no pdf").status_code for _ in range(3)] == [415, 415, 415]
    assert [send().status_code for _ in range(3)] == [200, 200, 429]
    assert 0 < int(send().headers["retry-after"]) <= 61
    assert client.get("/health").status_code == 200


def test_old_requests_do_not_count(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "CHECKS_PER_MINUTE", 1)
    upload.recent.append(upload.time.monotonic() - 61)
    assert send().status_code == 200


def test_a_second_check_waits_for_the_first_only_for_a_while(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "MAX_SECONDS", 0.01)
    with main.one_at_a_time:
        reply = send()
    assert reply.status_code == 503
    assert "try again" in reply.json()["detail"]
    monkeypatch.setitem(main.SETTINGS, "MAX_SECONDS", 30)
    assert send().status_code == 200


@pytest.mark.parametrize("data", [PDF, b"no pdf"])
def test_answer_and_log_line_have_the_same_new_id(caplog, data):
    with caplog.at_level(logging.INFO):
        first, second = send(data), send(data)
    assert first.json()["id"] == first.headers["x-request-id"] != second.json()["id"]
    assert f"id={first.json()['id']} " in caplog.text


def test_the_log_line_has_size_pages_and_labels_but_no_text(caplog):
    with caplog.at_level(logging.INFO):
        reply = send()
    line = next(r.getMessage() for r in caplog.records if r.getMessage().startswith("check id="))
    assert f"bytes={len(PDF)} pages=18 " in line
    assert "labels=matches:6,differs:2" in line
    for row in reply.json()["clauses"]:
        assert not row["quote"] or row["quote"][:20] not in caplog.text


def test_the_trace_has_the_id_and_each_step_but_no_text(caplog, monkeypatch):
    step = {"clause": "missed payments", "part": 0, "prompt_tokens": 900, "completion_tokens": 50}
    replies = [
        step | {"reply": {"quote": "Ravi Sample"}, "problem": 'The quote "Ravi Sample" is wrong.'},
        step | {"reply": None, "problem": "The server stopped."},
        step | {"reply": {"quote": "x"}, "problem": ""},
    ]
    monkeypatch.setattr(main.llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(main, "check_pages", lambda *_, steps, **__: steps.extend(replies) or [])
    with caplog.at_level(logging.INFO):
        given = send(Path("evals/agreements/made/made-09.pdf").read_bytes()).json()["id"]
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("trace ")]
    assert len(lines) == 4 and all(f"id={given} " in line for line in lines)
    assert "step=read pages=" in lines[0]
    assert "step=model clause=missed-payments part=0 prompt_tokens=900" in lines[1]
    assert [line.split("result=")[1] for line in lines[1:]] == ["refused", "no-reply", "used"]
    assert "Ravi" not in caplog.text


def test_the_log_line_of_a_failed_check_names_the_kind_beside_the_id(caplog, monkeypatch):
    monkeypatch.setattr(main, "check_file", lambda *_: {"pages": 3, "error": "ValueError"})
    with caplog.at_level(logging.INFO):
        given = send().json()["id"]
    line = next(r.getMessage() for r in caplog.records if f"check id={given}" in r.getMessage())
    assert "status=500" in line and "problem=ValueError" in line


def test_an_error_in_the_check_is_passed_on_by_its_kind_only(monkeypatch):
    def fail(data, **_):
        raise ValueError("Flat 12 of a buyer")

    monkeypatch.setattr(check_file, "check_pages", fail)
    assert check_file.answer(PDF, 100) == {"pages": 18, "error": "ValueError"}
