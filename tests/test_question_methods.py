"""Tests for the phase 6 ways to change the question before search: no model, no database.

Each test feeds made-up lists or forms and checks the rule from the phase 6 plan: every way gives
the reranker the same number of pieces, the original question always searches too, and a bad or
empty model output changes nothing.
"""

from evals.question_methods import (
    filter_docs,
    join_cut,
    named_docs,
    search_texts,
    take_turns,
)
from evals.question_scores import best_by_luck, changes

DOCS = [
    "act-2016",
    "rules-2017",
    "faq-website",
    "order-38-2022",
    "order-60-2024",
    "circular-36-2021",
]
DATES = {"act-2016": "2016-03-25", "rules-2017": "2017-04-20", "faq-website": ""}
DATES |= {"order-38-2022": "2022-12-13", "order-60-2024": "2024-09-03"}
DATES |= {"circular-36-2021": "2021-07-30"}


def test_join_cut_keeps_the_pool_size():
    original = list(range(50))
    other = list(range(100, 150))
    joined = join_cut([original, other], 50)
    assert len(joined) == 50
    # The first place of each list ties, and the tie goes to the first list: the original.
    assert joined[:2] == [0, 100]


def test_take_turns_gives_each_part_a_place():
    assert take_turns([[1, 2, 3], [4, 2, 5]]) == [1, 4, 2, 3, 5]


def test_take_turns_cut_fills_the_pool_when_parts_overlap():
    first, second = list(range(50)), list(range(25, 75))
    pool = take_turns([first, second])[:50]
    assert len(set(pool)) == 50


def test_search_texts_skip_broken_output_and_single_split():
    outputs = {
        "rewrite": {"question": "Must a real estate agent register?"},
        "versions": None,
        "split": {"parts": ["only one part"]},
        "imagined_answer": {"passage": "No real estate agent shall act without registration."},
    }
    texts = search_texts(outputs)
    assert texts["rewrite"] == [("Must a real estate agent register?", "query")]
    assert "versions" not in texts
    # One part is the same as the original question, so it needs no search of its own.
    assert "split" not in texts
    # The imagined passage plays the role of a document, so it gets no query line.
    assert texts["imagined_answer"][0][1] == "document"


def test_filter_docs_keeps_papers_without_a_date():
    form = {"types": ["faq", "order"], "from_year": 2022, "to_year": None}
    assert filter_docs(form, DOCS, DATES) == ["faq-website", "order-38-2022", "order-60-2024"]


def test_empty_filter_changes_nothing():
    assert filter_docs({"types": [], "from_year": None, "to_year": None}, DOCS, DATES) is None
    assert filter_docs(None, DOCS, DATES) is None


def test_named_docs_finds_papers_we_hold():
    assert named_docs("As per Order 38/2022 the builder may", DOCS) == ["order-38-2022"]
    assert named_docs("Explain MahaRERA Order No. 72/2025", DOCS) == []
    assert named_docs("Circular 36/2021 says", DOCS) == ["circular-36-2021"]


def test_changes_count_won_and_lost():
    assert changes([True, False, True, False], [True, True, False, False]) == [0, -1, 1, 0]


def test_best_by_luck_is_zero_when_nothing_changes():
    assert best_by_luck([[0, 0, 0], [0, 0, 0]], rounds=200) == 0


def test_best_by_luck_grows_with_more_useless_tries():
    one = [[1, -1] * 20]
    many = [[1, -1] * 20, [-1, 1] * 20, [1, 1, -1, -1] * 10, [-1, -1, 1, 1] * 10]
    assert best_by_luck(many, rounds=500) >= best_by_luck(one, rounds=500)
