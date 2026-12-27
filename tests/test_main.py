"""Tests the web API: which files it takes, what it answers, and that it keeps no text.

pytest runs it, with the made agreements in evals/agreements/made/. No server is started.
"""

import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import main

MADE = Path("evals/agreements/made")
client = TestClient(main.app)


@pytest.fixture(autouse=True)
def no_checks_before():
    main.recent.clear()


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
