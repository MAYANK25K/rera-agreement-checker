"""Tests for the texts that reach the model in phase 6: the first 8, and the note on an old piece."""

from app import answer
from evals.run_e import answer_file, sent_texts


def pieces(n):
    return [{"id": i, "doc": "act-2016", "page": 1, "text": f"piece {i}"} for i in range(n)]


def test_only_the_first_eight_pieces_go():
    assert [p["id"] for p in sent_texts(pieces(12))] == list(range(8))


def test_the_app_puts_the_new_words_into_every_prompt():
    old = {"id": 99, "doc": "rules-2017", "page": 94}
    old["text"] = (
        "subject to a minimum of rupees fifty thousand only and a maximum of rupees ten lakhs;"
    )
    system = answer.messages("What is the fee?", [old])[0]["content"]
    assert "fifty thousand only and a maximum" not in system
    assert "[replaced from 2019-06-06" in system


def test_wrong_words_still_get_a_note_in_the_prompt():
    old = {"id": 98, "doc": "order-38-2022", "page": 5}
    old["text"] = (
        "(excluding basements and podiums) within one month from the date of issue of occupancy certificate."
    )
    system = answer.messages("When?", [old])[0]["content"]
    assert "NOTE, WRONG TODAY" in system


def test_the_answer_file_gets_a_new_name_with_a_tag():
    assert answer_file("baseline").name == "phase-6-answers-baseline.json"
    assert answer_file("baseline", "swap").name == "phase-6-answers-baseline-swap.json"
