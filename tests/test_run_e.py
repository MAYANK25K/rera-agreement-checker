"""Tests for the texts that evals/run_e.py sends to the model: the first 8, with or without notes."""

from evals.run_e import sent_texts

ROW = {"doc": "rules-2017", "quote": "minimum of rupees fifty thousand only", "kind": "replaced"}
ROW |= {"since": "2019-06-06", "better": "rules-2019-amendment page 4", "better_quote": "ten"}


def pieces(n):
    return [{"id": i, "doc": "act-2016", "page": 1, "text": f"piece {i}"} for i in range(n)]


def test_only_the_first_eight_pieces_go():
    assert [p["id"] for p in sent_texts(pieces(12), notes=False)] == list(range(8))


def test_an_old_piece_gets_its_note_only_when_notes_are_on():
    old = {
        "id": 99,
        "doc": "rules-2017",
        "page": 94,
        "text": "a minimum of rupees fifty thousand only",
    }
    with_note = sent_texts([old], notes=True, rows=[ROW])
    assert with_note[0]["note"].startswith("NOTE, OLD WORDS")
    assert "note" not in sent_texts([old], notes=False, rows=[ROW])[0]
