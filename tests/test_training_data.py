"""Tests for the training questions: a test question never gets in, and a cut-off reply is counted.

pytest runs it. A fake chat gives the replies, so no server is needed.
"""

import json

import pytest

from evals import make_training_questions
from evals.check_labels import read_rows
from evals.run import EVALS
from evals.training_data import CLOSE, clean, closest, same_quote

TEXT = "The registration granted under this rule shall be valid for a period of five years."
PIECES = {7: {"id": 7, "text": TEXT}, 10: {"id": 10, "text": TEXT}}
QUOTE = "shall be valid for a period of five years"
TESTS = [r["question"] for r in read_rows(EVALS / "questions.csv")]


def line(*questions, piece=7, quote=QUOTE):
    return {"piece": piece, "questions": [{"question": q, "quote": quote} for q in questions]}


@pytest.mark.parametrize("change", [str.upper, lambda q: f"Sir please tell me: {q}", str])
def test_every_test_question_is_caught(change):
    # Also with capitals and with words added in front.
    assert all(closest(change(q), TESTS)[0] >= CLOSE for q in TESTS)
    assert clean([line(change(TESTS[0]))], PIECES, TESTS)[1] == {"close to a test question": 1}


def test_a_new_question_is_kept_once_and_with_its_side():
    question = "For how many years does a broker stay on the register?"
    lines = [line(question, question), line("Broker licence kab khatam hoti hai?", piece=10)]
    kept, dropped = clean(lines, PIECES, TESTS)
    assert [k["side"] for k in kept] == ["training", "validation"]
    assert dropped == {"comes twice": 1}


def test_a_quote_that_is_not_in_the_piece_drops_the_question():
    made_up = line("How long is it valid?", quote="shall be valid for a period of nine years")
    assert clean([made_up], PIECES, TESTS)[1] == {"quote not in the piece": 1}


@pytest.mark.parametrize(
    "label", ["valid for a period of five\nyears", f"Note. {QUOTE.upper()}, then more."]
)
def test_a_quote_that_shares_its_words_with_a_label_drops_the_question(label):
    # The question sounds new, but its answer is the answer of a test question.
    row = line("For how many years does a broker stay on the register?")
    assert clean([row], PIECES, TESTS, [label])[1] == {"same quote as a test question": 1}


@pytest.mark.parametrize(
    "label",
    [
        "the ‘carpet area’ of the flat – without balconies",  # other quote marks and dash
        "As said above, the 'carpet area' of the flat counts.",  # only the first half is shared
        "no balcony ... 'carpet area' of the flat - without",  # a shortened quote
    ],
)
def test_the_kind_of_mark_and_a_half_shared_quote_do_not_hide_a_label(label):
    assert same_quote('the "carpet area" of the flat - without balconies', [label])


@pytest.mark.parametrize(
    "label",
    [
        "the promoter shall form a society within three months",  # a few common words
        "the allottee shall pay interest within thirty days of the notice",
    ],
)
def test_a_few_common_words_are_not_the_same_quote(label):
    assert not same_quote("the promoter shall return the money within thirty days", [label])


def test_a_whole_shared_sentence_in_two_long_quotes_is_the_same_quote():
    shared = "the promoter shall compensate the allottees in case of any loss caused to him"
    other = "Words that only one of the two texts has, and that go on for a long time. " * 3
    assert same_quote(f"{other}{shared}", [f"{shared}, and {other[::-1]}"])


def test_replies_are_saved_as_they_come_and_a_cut_off_one_is_counted(monkeypatch, tmp_path):
    pieces = [{"id": n, "text": TEXT * 3} for n in (1, 2, 3)]
    replies = [json.dumps({"questions": []}), '{"questions": [{"que', json.dumps({"questions": []})]
    monkeypatch.setattr(make_training_questions, "searched_pieces", lambda _: pieces)
    monkeypatch.setattr(make_training_questions.llm, "model_name", lambda: "fake")
    monkeypatch.setattr(make_training_questions.llm, "chat", lambda *_, **__: (replies.pop(0), {}))
    out = tmp_path / "raw.jsonl"
    make_training_questions.main("x", "1", "2", out)
    assert len(replies) == 1
    make_training_questions.main("x", "1", None, out)
    lines = make_training_questions.read_lines(out)
    assert [x["piece"] for x in lines] == [1, 2, 3]
    assert clean(lines, {}, TESTS)[1] == {"reply cut off": 1}
