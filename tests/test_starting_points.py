"""Tests the parts of the two starting points that need no model server.

pytest runs it. The GitHub check has no graphics card, so the model calls are replaced
by small stand-ins, and only our own logic is tested here.
"""

import pytest

from app import answer, cut, search
from evals import metrics, run


def test_pieces_never_run_over_two_pages():
    pieces = cut.fixed_pieces("act-2016", {3: "a" * 2500, 4: "b" * 10}, size=1000)
    assert [(p["page"], len(p["text"])) for p in pieces] == [
        (3, 1000),
        (3, 1000),
        (3, 500),
        (4, 10),
    ]


def test_cosine_ignores_length_and_sees_direction():
    assert search.cosine([1, 0], [5, 0]) == pytest.approx(1.0)
    assert search.cosine([1, 0], [0, 3]) == pytest.approx(0.0)


def test_top_k_puts_the_closest_first():
    vectors = [[0, 1], [1, 0], [1, 1]]
    assert search.top_k([1, 0.1], vectors, k=2) == [1, 2]


def test_texts_are_numbered_with_document_and_page():
    text = answer.numbered([{"doc": "act-2016", "page": 14, "text": "ten per cent"}])
    assert text == "[1] act-2016, page 14\nten per cent"


def test_question_comes_after_the_texts():
    # The long, unchanging part must come first, so the server can reuse it for the next question.
    first, last = answer.messages("How long?", [{"doc": "x", "page": 1, "text": "five years"}])
    assert "five years" in first["content"] and last == {"role": "user", "content": "How long?"}


def test_refusal_is_found_in_any_case():
    assert answer.refused("i did not find this.")
    assert not answer.refused("Within thirty days [2].")


def test_replaced_documents_are_left_out():
    docs = run.documents()
    assert "faq-2019" not in docs and "order-35-2022" not in docs
    # Replaced only in part: it still holds rules that are valid today.
    assert "rules-2017" in docs


def test_smallest_documents_fill_the_window_first(monkeypatch):
    monkeypatch.setattr(run.llm, "count_tokens", len)
    monkeypatch.setattr(run, "WINDOW", len(answer.RULES) + run.ROOM + 200)
    docs = {"big": {1: "x" * 180}, "small": {1: "y" * 50}, "tiny": {1: "z" * 10}}
    assert run.fit_documents(docs) == ["tiny", "small"]


ROW = {"doc": "act-2016", "page": "15", "quote": "within a period of five years by the allottee"}
ROW |= {"doc_2": "", "page_2": "", "quote_2": ""}


def test_a_piece_is_right_when_it_holds_part_of_the_quote():
    # The cut fell inside the quote: 34 of its letters are at the start of this piece.
    piece = {"doc": "act-2016", "page": 15, "text": "aperiod of five years by the allottee from"}
    assert metrics.is_right(piece, metrics.label_sources(ROW))


@pytest.mark.parametrize(
    "piece",
    [
        {"doc": "act-2016", "page": 16, "text": "within a period of five years by the allottee"},
        {"doc": "rules-2017", "page": 15, "text": "within a period of five years by the allottee"},
        {"doc": "act-2016", "page": 15, "text": "five years"},
    ],
)
def test_other_pages_and_short_matches_are_not_right(piece):
    assert not metrics.is_right(piece, metrics.label_sources(ROW))
