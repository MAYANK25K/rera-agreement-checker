"""Tests for the one door of the app: a question goes in, a checked answer comes out.

pytest runs it. Search, reranker and the checked answer are replaced by fakes, so the test shows
only how app/ask.py joins them: 50 pieces by meaning, 8 kept by the reranker, the same search
used again for better words. No server and no database are needed.
"""

from app import ask

PIECES = [{"id": n, "doc": "act-2016", "page": n, "text": f"piece {n}"} for n in range(50)]


def fakes(monkeypatch):
    seen = {}

    def meaning_search(conn, vector, docs, k):
        seen["k"], seen["docs"] = k, docs
        return PIECES[:k]

    def rerank(words, found, scorer, keep):
        seen.setdefault("words", []).append(words)
        return found[::-1][:keep]

    def checked_answer(question, clauses, search):
        seen["clauses"], seen["search"] = clauses, search
        return {"status": "answered", "answer": "yes"}

    monkeypatch.setattr(ask, "meaning_search", meaning_search)
    monkeypatch.setattr(ask, "question_vector", lambda words: [0.0])
    monkeypatch.setattr(ask, "rerank", rerank)
    monkeypatch.setattr(ask, "server_scorer", lambda url: None)
    monkeypatch.setattr(ask, "checked_answer", checked_answer)
    return seen


def test_the_door_searches_50_and_gives_the_best_8(monkeypatch):
    seen = fakes(monkeypatch)
    result = ask.ask("Refund time?", conn=None, docs=["act-2016"])
    assert result["status"] == "answered"
    assert seen["k"] == 50 and seen["docs"] == ["act-2016"]
    assert [c["id"] for c in seen["clauses"]] == list(range(49, 41, -1))


def test_the_second_search_uses_the_same_way_to_search(monkeypatch):
    seen = fakes(monkeypatch)
    monkeypatch.setattr(ask, "SEARCH_AGAIN", True)
    ask.ask("Refund time?", conn=None, docs=["act-2016"])
    assert len(seen["search"]("rate of interest")) == 8
    assert seen["words"] == ["Refund time?", "rate of interest"]


def test_without_the_second_search_none_is_given(monkeypatch):
    seen = fakes(monkeypatch)
    monkeypatch.setattr(ask, "SEARCH_AGAIN", False)
    ask.ask("Refund time?", conn=None, docs=["act-2016"])
    assert seen["search"] is None


def test_replaced_documents_are_not_searched():
    # sources.csv says faq-website replaces faq-2019 as a whole (phase 2), so search never sees it.
    docs = ask.searched_documents()
    assert "faq-website" in docs and "faq-2019" not in docs
