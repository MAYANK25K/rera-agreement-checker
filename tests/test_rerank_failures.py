"""Tests for the helpers that find questions whose right piece is in the pool but not in the top 5.

The numbers are worked out by hand in the comments.
"""

from evals.check_labels import squeeze
from evals.rerank_failures import first_right_place, place_class, summarize_places

# One source: document d, page 1, a 30+ letter quote. A piece is right when it holds part of it.
# label_sources squeezes the quote the same way, so the test does too.
QUOTE = "the promoter shall not take more than ten percent"
SOURCES = [("d", "1", squeeze(QUOTE))]


def piece(text, doc="d"):
    return {"doc": doc, "page": 1, "last_page": 1, "text": text}


def test_the_place_is_counted_from_one_and_is_none_when_no_piece_is_right():
    ranked = [
        piece("something else"),
        piece("here the promoter shall not take more than ten percent"),
    ]
    assert first_right_place(ranked, SOURCES) == 2
    assert first_right_place([piece("nothing")], SOURCES) is None
    assert first_right_place([], SOURCES) is None


def test_a_piece_of_another_document_is_never_right():
    assert first_right_place([piece(QUOTE, doc="other")], SOURCES) is None


def test_the_class_says_where_the_first_right_piece_stands():
    assert place_class(1) == "in the top 5"
    assert place_class(5) == "in the top 5"
    assert place_class(6) == "in the pool, not in the top 5"
    # The reranker pool is 50 pieces, as the brief says.
    assert place_class(50) == "in the pool, not in the top 5"
    assert place_class(51) == "not in the pool"
    assert place_class(None) == "not in the pool"


def test_the_summary_counts_each_class_once_per_question():
    # Places 2, 7, 50, None, 12: one in the top 5, three later in the pool, one missing.
    rows = [{"id": f"q{n}", "group": "g", "place": p} for n, p in enumerate([2, 7, 50, None, 12])]
    out = summarize_places(rows)
    assert out["counts"] == {
        "in the top 5": 1,
        "in the pool, not in the top 5": 3,
        "not in the pool": 1,
    }
    assert out["missed_by_five"] == ["q1", "q2", "q4"]
