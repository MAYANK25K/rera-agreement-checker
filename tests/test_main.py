"""Tests the web API: which files it takes, what it answers, and that it keeps no text.

pytest runs it, with the made agreements in evals/agreements/made/. No server is started.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app import llm, main, upload
from evals.drawn_attacks import unread
from evals.small_pdf import build, show

MADE = Path("evals/agreements/made")
# One empty page, as a scan looks to a program that reads only text.
NO_TEXT = b"""%PDF-1.7\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[3 0 R]
/Count 1>>endobj 3 0 obj<</Type/Page/Parent 2 0 R>>endobj trailer<</Root 1 0 R>>\n%%EOF"""
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def fresh_start(monkeypatch):
    """No old requests, and nothing listens there, so no test uses a model that runs here."""
    upload.recent.clear()
    monkeypatch.setattr(llm, "LLM_URL", "http://127.0.0.1:9/v1")


def send(data):
    return client.post("/check", content=data, headers={"Content-Type": "application/pdf"})


def results(name):
    reply = send((MADE / name).read_bytes())
    assert reply.status_code == 200
    return {row["clause"]: row for row in reply.json()["clauses"]}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_agreement_that_follows_the_rules_matches():
    rows = results("made-01.pdf")
    assert len(rows) == 8
    assert {row["label"] for row in rows.values()} == {"matches"}


def test_api_answers_without_a_chat_server():
    # made-09 has clauses that code is not sure about, so here the model would be asked.
    rows = results("made-09.pdf").values()
    assert len(rows) == 8 and "not sure" in {row["label"] for row in rows}
    # The page texts came back from another process as JSON, where a page number is a word.
    assert all(isinstance(row["page"], int) for row in rows if row["quote"])


@pytest.mark.parametrize(
    ("step", "start"),
    [
        (
            {"prompt_tokens": 1, "reply": {}, "problem": ""},
            f"code and {llm.ANSWER_MODEL}, prompt clause-",
        ),
        # The server stopped before the first reply.
        ({"reply": None, "problem": "The server stopped."}, "code only"),
    ],
)
def test_answer_says_what_did_the_check(monkeypatch, step, start):
    data = (MADE / "made-09.pdf").read_bytes()  # code is not sure about some of its clauses
    assert send(data).json()["checked_by"] == "code only"
    monkeypatch.setattr(main.llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(main, "check_pages", lambda _, steps, **__: steps.append(step) or [])
    assert send(data).json()["checked_by"].startswith(start)


def test_without_our_model_nothing_runs_outside_the_time_limit(monkeypatch):
    monkeypatch.setattr(main.llm, "answer_model_is_on", lambda: False)
    monkeypatch.setattr(main, "check_pages", lambda *_, **__: 1 / 0)
    assert send((MADE / "made-09.pdf").read_bytes()).status_code == 200


def test_the_answer_names_the_pages_with_words_that_we_could_not_read():
    drawing, more = unread()["bad-picture"]
    body = send(build([show(["A first page with words. " * 3]), drawing], **more)).json()
    assert body["unread"] == [2]


def test_the_model_does_not_run_when_code_is_sure(monkeypatch):
    monkeypatch.setattr(main, "check_pages", lambda *_, **__: 1 / 0)
    assert send((MADE / "made-01.pdf").read_bytes()).json()["checked_by"] == "code only"


def test_two_checks_overlap_after_the_pdf_is_read(monkeypatch):
    # Each check waits here for the other one. With one lock around all, this would time out.
    both, locked = Barrier(2, timeout=5), []

    def read(data, *limits):
        locked.append(main.one_at_a_time.locked())
        return {"pages": 1, "texts": {1: "text"}, "clauses": [{"label": "not sure"}]}

    def check(pages, **_):
        both.wait()
        return []

    monkeypatch.setattr(main, "check_file", read)
    monkeypatch.setattr(main.llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(main, "check_pages", check)
    with ThreadPoolExecutor(2) as pool:
        answers = list(pool.map(main.run_check, [b"one", b"two"]))
    assert [answer["clauses"] for answer in answers] == [[], []]
    assert locked == [True, True]


def test_changed_clauses_differ_and_name_the_source():
    rows = results("made-05.pdf")
    assert [name for name, row in rows.items() if row["label"] == "differs"] == [
        "missed payments",
        "parking",
    ]
    row = rows["missed payments"]
    assert row["quote"] and row["page"] == 7 and row["rule_quote"]
    assert row["doc_title"] == "Order 38/2022: clauses that may not be changed"
    assert row["doc_link"].startswith("https://")


@pytest.mark.parametrize(
    ("data", "status", "words"),
    [
        (b"", 400, "empty"),
        (b"Dear Sir, this is a letter.", 415, "not a PDF"),
        (b"%PDF-1.7 and then nothing useful", 422, "could not open"),
        (NO_TEXT, 422, "no text"),
    ],
)
def test_a_bad_file_gets_a_clear_message(data, status, words):
    reply = send(data)
    assert reply.status_code == status
    assert words in reply.json()["detail"]


def test_a_too_large_file_is_refused(monkeypatch):
    monkeypatch.setitem(main.SETTINGS, "MAX_MB", 0.001)
    reply = send((MADE / "made-01.pdf").read_bytes())
    assert reply.status_code == 413
    assert "too large" in reply.json()["detail"]


def test_a_failed_check_never_shows_or_logs_the_text(monkeypatch, caplog):
    def fail(*_):
        raise ValueError("Flat 12 of a buyer")

    monkeypatch.setattr(main, "check_file", fail)
    with caplog.at_level(logging.DEBUG):
        reply = send((MADE / "made-01.pdf").read_bytes())
    assert reply.status_code == 500
    assert "Flat 12" not in reply.text + caplog.text
    assert "ValueError" in caplog.text


@pytest.mark.parametrize("works", [True, False])
def test_the_upload_is_never_written_to_disk(monkeypatch, tmp_path, works):
    # The check gets the bytes, so there is no file to delete, also when it fails.
    seen = []

    def check(data, *limits):
        seen.append(type(data))
        return {"pages": 1, "clauses": []} if works else 1 / 0

    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    monkeypatch.setattr(main, "check_file", check)
    send((MADE / "made-01.pdf").read_bytes())
    assert seen == [bytes]
    assert list(tmp_path.iterdir()) == []


def test_an_error_in_the_model_step_keeps_the_result_of_code(monkeypatch):
    data = (MADE / "made-09.pdf").read_bytes()
    code = send(data).json()["clauses"]
    monkeypatch.setattr(main.llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(main, "check_pages", lambda *_, **__: 1 / 0)
    reply = send(data)
    assert (reply.status_code, reply.json()["clauses"]) == (200, code)


def test_a_scan_with_a_hidden_text_layer_gets_a_clear_answer():
    # Scanner programs put invisible text under the picture of the page.
    drawing, more = unread()["bad-picture"]
    hidden = "3 Tr " + show(["No claim for defects is allowed. " * 3])
    reply = send(build([drawing + " " + hidden], **more))
    assert reply.status_code == 422
    assert "scan" in reply.json()["detail"]


def test_the_answer_says_where_each_clause_stands():
    """The page draws the agreement itself and puts the marker there."""
    body = send((MADE / "made-04.pdf").read_bytes()).json()
    assert len(body["sizes"]) > 1
    for row in body["clauses"]:
        assert bool(body["marks"][row["clause"]]["places"]) == bool(row["page"]), row["clause"]


def test_a_problem_with_the_marks_keeps_the_result(monkeypatch):
    def broken(*_):
        raise OSError("private text")

    monkeypatch.setattr(main, "mark_file", broken)
    reply = send((MADE / "made-04.pdf").read_bytes())
    assert reply.status_code == 200 and len(reply.json()["clauses"]) == 8
    assert reply.json()["marks"] == {} and "private text" not in reply.text
