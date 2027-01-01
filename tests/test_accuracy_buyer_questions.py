"""Tests for the search with stored buyer questions, with fake vectors and made-up files.

pytest runs it. No model and no database are needed.
"""

import pytest

from evals import accuracy_buyer_questions as bq
from evals.compare_rerank import read_json, write_json

TEXT = "the promoter shall refund the money within thirty days"


def line(piece, *quotes):
    return {"piece": piece, "questions": [{"question": f"ask {q}", "quote": q} for q in quotes]}


def test_only_a_question_with_a_real_quote_is_stored_with_its_piece():
    pieces = {1: {"id": 1, "text": TEXT}, 2: {"id": 2, "text": "something else"}}
    cut_off = {"piece": 2, "questions": None}
    lines = [line(1, "shall refund the money within", "shall keep the money for ever"), cut_off]
    assert bq.stored_questions(lines, pieces) == [
        {"id": 1, "text": "ask shall refund the money within"}
    ]


def test_a_piece_gets_the_best_of_its_text_and_its_questions():
    ids, vectors = [1, 2, 3, 2], [[1, 0.5], [0, 1], [1, 1], [1, 0]]
    ranked = bq.best_pieces([1, 0], ids, vectors)
    assert [i for i, _ in ranked] == [2, 1, 3]
    assert ranked[0][1] == pytest.approx(1)


def test_the_list_is_cut_to_fifty_different_pieces():
    ids = [*range(60), *range(60)]
    ranked = bq.best_pieces([1, 0], ids, [[1, n] for n in range(120)])
    assert [i for i, _ in ranked] == list(range(50))


def test_the_check_counts_equal_lists():
    rows = [{"id": "a", "found": [1, 2]}, {"id": "b", "found": [2, 1]}, {"id": "c", "found": [3]}]
    old = [{"id": "a", "found": [1, 2]}, {"id": "b", "found": [1, 2]}, {"id": "c", "found": [4]}]
    assert bq.same_lists(rows, old) == {"questions": 3, "same_order": 1, "same_pieces": 2}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """One piece text far from the question, whose stored question is close to it."""
    pieces = [{"id": 1, "text": "near"}, {"id": 2, "text": TEXT}]
    vectors = {"near": [1, 1], TEXT: [0, 1], "ask shall refund the money within": [1, 0.1]}
    monkeypatch.setattr(bq, "RESULTS", tmp_path)
    monkeypatch.setattr(bq, "searched_pieces", lambda _: pieces)
    monkeypatch.setattr(bq, "read_lines", lambda _: [line(2, "shall refund the money within")])
    monkeypatch.setattr(bq, "embed_pieces", lambda rows: [vectors[r["text"]] for r in rows])
    monkeypatch.setattr(bq, "question_vector", lambda _: [1, 0])
    monkeypatch.setattr(bq, "read_rows", lambda _: [{"id": "q-001", "question": "my money"}])
    write_json(tmp_path / "phase-5-pool.json", {"rows": [{"id": "q-001", "found": [1, 2]}]})
    return tmp_path


def test_the_daily_run_saves_the_list_and_the_check_of_the_plain_search(folder):
    bq.main("pieces")
    saved = read_json(folder / "accuracy-buyer-questions.json")
    assert saved["rows"][0]["found"] == [2, 1]
    assert saved["questions"] == "questions.csv"
    assert saved["plain_list_against_phase_5"]["same_order"] == 1


def test_other_questions_get_a_file_of_their_own_and_no_check(folder):
    bq.main("pieces", "made_up.csv")
    saved = read_json(folder / "accuracy-made_up-buyer-questions.json")
    assert saved["questions"] == "made_up.csv"
    assert "plain_list_against_phase_5" not in saved
    assert not (folder / "accuracy-buyer-questions.json").exists()
