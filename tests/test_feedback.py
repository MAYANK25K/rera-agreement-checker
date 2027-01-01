"""Tests the thumbs up and down: what is stored, what is refused, and the list for the owner.

pytest runs it. Every test writes into its own folder. No server is started.
"""

import csv
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import feedback, main
from evals import check_feedback

client = TestClient(main.app)
DOWN = {"id": "1a2b3c4d", "up": False, "clause": "defects", "reason": "The result is wrong."}


@pytest.fixture(autouse=True)
def votes(monkeypatch, tmp_path):
    monkeypatch.setattr(feedback, "FILE", tmp_path / "votes.csv")
    monkeypatch.setattr(feedback, "open_ids", {DOWN["id"]: 3, "2a2b3c4d": 3})
    return tmp_path / "votes.csv"


def rows(file):
    with file.open(encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


def test_a_vote_is_stored_with_the_id_of_the_check(votes):
    assert client.post("/feedback", json=DOWN).status_code == 200
    assert client.post("/feedback", json={"id": "1a2b3c4d", "up": True}).status_code == 200
    down, up = rows(votes)
    assert (down["id"], down["vote"], down["clause"]) == ("1a2b3c4d", "down", "defects")
    assert down["reason"] == DOWN["reason"] and up["vote"] == "up"
    assert list(down) == ["date", "id", "vote", "clause", "reason"]


@pytest.mark.parametrize(
    "change",
    [
        {"reason": "I am Ravi Sample, call 9800000001"},  # free text could hold a name
        {"reason": ""},  # a thumbs down needs a reason
        {"clause": "Flat 12"},
        {"id": "Ravi Sample"},
        {"note": "one more field"},
    ],
)
def test_only_fixed_words_are_stored(votes, change):
    reply = client.post("/feedback", json=DOWN | change)
    assert reply.status_code == 422
    assert not votes.exists()


@pytest.mark.parametrize(
    "body",
    [
        b'"\xff"',  # no valid UTF-8
        b'{"id": "\\ud800", "up": true}',  # half of a letter, which no reply can hold
        b'{"id": "Ravi Sample", "up": true}',
        b"[" * 1900,
        b"",
    ],
)
def test_a_broken_vote_is_refused_and_not_sent_back(votes, body):
    careful = TestClient(main.app, raise_server_exceptions=False)
    reply = careful.post("/feedback", content=body)
    assert (reply.status_code, reply.json()) == (422, {"detail": feedback.NO_VOTE})
    assert not votes.exists()


def test_a_huge_vote_is_refused_with_a_short_reply():
    reply = client.post("/feedback", content=b"a" * 50_000)
    assert reply.status_code == 413
    assert len(reply.content) < 200


def test_only_a_real_check_gets_votes_and_only_a_few(votes):
    assert client.post("/feedback", json=DOWN | {"id": "00000000"}).status_code == 409
    replies = [client.post("/feedback", json=DOWN).status_code for _ in range(4)]
    assert replies == [200, 200, 200, 409]
    assert len(rows(votes)) == 3


def test_old_checks_are_forgotten(monkeypatch):
    monkeypatch.setattr(feedback, "MOST_OPEN", 2)
    for name in ("one", "two"):
        feedback.open_votes(name)
    assert list(feedback.open_ids) == ["one", "two"]


def test_a_finished_check_can_get_a_vote():
    data = Path("evals/agreements/made/made-01.pdf").read_bytes()
    given = client.post("/check", content=data).json()["id"]
    assert client.post("/feedback", json={"id": given, "up": True}).status_code == 200


def test_a_full_file_takes_no_more_votes(votes, monkeypatch):
    monkeypatch.setattr(feedback, "MOST_BYTES", 10)
    assert client.post("/feedback", json=DOWN).status_code == 200
    reply = client.post("/feedback", json=DOWN)
    assert reply.status_code == 503 and "full" in reply.json()["detail"]
    assert len(rows(votes)) == 1


def test_the_page_offers_the_same_reasons():
    words = Path("web/src/words.js").read_text(encoding="utf-8")
    for reason in feedback.REASONS + feedback.ANSWER_REASONS:
        assert words.count(f'"{reason}"') == 1


def test_a_vote_about_an_answer_is_known_by_its_reason(votes):
    vote = DOWN | {"clause": "", "reason": "The answer is wrong."}
    assert client.post("/feedback", json=vote).status_code == 200
    assert rows(votes)[0]["reason"] == "The answer is wrong."


def test_only_a_checked_thumbs_down_becomes_a_case(votes, capsys):
    client.post("/feedback", json=DOWN)
    client.post("/feedback", json=DOWN | {"id": "2a2b3c4d"})
    client.post("/feedback", json={"id": "3a2b3c4d", "up": True})
    check_feedback.main()
    listed = votes.with_name("votes-to-check.csv")
    assert [r["id"] for r in rows(listed)] == ["1a2b3c4d", "2a2b3c4d"]
    assert "0 are real" in capsys.readouterr().out
    text = listed.read_text(encoding="utf-8")
    listed.write_text(text.replace("wrong.,,", "wrong.,yes,seen in my copy", 1), encoding="utf-8")
    check_feedback.main()
    # The mark of the owner stays, and only this vote is named as a new case.
    assert [r["real"] for r in rows(listed)] == ["yes", ""]
    out = capsys.readouterr().out
    assert "1 are real" in out and "1a2b3c4d" in out and "2a2b3c4d" not in out
