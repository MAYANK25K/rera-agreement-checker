"""Tests for the texts that reach the model in phase 6: the first 8, and the note on an old piece."""

from app import answer
from evals.run_e import sent_texts


def pieces(n):
    return [{"id": i, "doc": "act-2016", "page": 1, "text": f"piece {i}"} for i in range(n)]


def test_only_the_first_eight_pieces_go():
    assert [p["id"] for p in sent_texts(pieces(12))] == list(range(8))


def test_the_app_puts_the_note_into_every_prompt():
    old = {"id": 99, "doc": "rules-2017", "page": 94}
    old["text"] = (
        "subject to a minimum of rupees fifty thousand only and a maximum of rupees ten lakhs;"
    )
    system = answer.messages("What is the fee?", [old])[0]["content"]
    assert "NOTE, OLD WORDS" in system
    assert "2019-06-06" in system
