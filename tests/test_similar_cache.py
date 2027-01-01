"""Tests for the similar-question experiment: the pairs are real, and the limit is counted right.

pytest runs it. Every quote of evals/cache_pairs.csv must stand in the page text of its document.
"""

import pytest

from data.get_docs import DATA, read_pages
from evals.check_labels import read_rows, squeeze
from evals.closeness import share_of_words, topic_overlap
from evals.similar_cache import LOOK_ALIKE, PAIRS, hits, report


def test_every_answer_of_a_pair_has_its_real_quote():
    texts = {}
    for row in read_rows(PAIRS):
        for side in "ab":
            doc = row[f"doc_{side}"]
            pages = texts.setdefault(doc, read_pages(DATA / "text" / f"{doc}.txt"))
            assert squeeze(row[f"quote_{side}"]) in squeeze(" ".join(pages.values())), row["id"]


def test_look_alikes_have_other_answers_and_same_pairs_have_one():
    for row in read_rows(PAIRS):
        assert (row["answer_a"] != row["answer_b"]) == (row["kind"] == LOOK_ALIKE), row["id"]


def rows(*pairs):
    return [{"kind": kind, "score": score} for kind, score in pairs]


def test_a_limit_must_lie_above_every_look_alike():
    mixed = rows(("look-alike", 0.9), ("same", 0.95), ("same", 0.8), ("same", 0.7))
    assert report(mixed)["same_pairs_above_it"] == 1
    assert not report(mixed)["keep"]
    assert report(rows(("look-alike", 0.6), ("same", 0.8), ("same", 0.5)))["keep"]
    assert hits(mixed, 0.8) == {"limit": 0.8, "wrong": 1, "useful": 2}


def test_shares_of_words():
    assert share_of_words("Refund in 30 days?", "refund in 45 days") == pytest.approx(3 / 5)
    assert share_of_words("", "") == 0.0
    # The small words are left out, and an added sentence does not hide the repeated question.
    assert topic_overlap("What is the fee?", "I am new here. What is the fee?") == 1.0
    assert topic_overlap("What is the fee?", "What is the rate?") == 0.0
