"""Tests for the page picture experiment: which pages are searched, and how a label page is counted.

pytest runs it. No model and no PDF is needed.
"""

from evals.compare_pages import compare, pages_of
from evals.page_search import pages

PIECES = {
    1: {"doc": "act-2016", "page": 14, "last_page": 15},
    2: {"doc": "act-2016", "page": 15, "last_page": 15},
    3: {"doc": "faq-website", "page": 2, "last_page": 2},
}
ROW = {"id": "q-1", "group": "trick", "doc": "act-2016", "page": "15", "quote": "x", "doc_2": ""}


def test_replaced_documents_are_not_searched():
    docs = {doc for doc, _ in pages()}
    assert "act-2016" in docs
    assert not docs & {"faq-2019", "order-35-2022"}


def test_pages_of_pieces_come_once_and_in_order():
    assert pages_of([1, 2, 3], PIECES) == [("act-2016", 14), ("act-2016", 15), ("faq-website", 2)]


def test_a_label_page_must_be_among_the_first_five():
    others = [["act-2016", n] for n in range(1, 6)]
    late = compare({"q-1": [*others, ["act-2016", 15]]}, [(ROW, [1], {})], PIECES)
    assert (late["today"], late["page_images"], late["lost"]) == (1, 0, ["q-1"])
    early = compare({"q-1": [["act-2016", 15], *others]}, [(ROW, [3], {})], PIECES)
    assert (early["today"], early["page_images"], early["won"]) == (0, 1, ["q-1"])
