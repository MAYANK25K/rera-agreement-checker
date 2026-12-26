"""Tests that starting point C asks the model only when a piece is close enough, and sends a budget.

No server is needed: the function that writes the answer is replaced by a stand-in.
"""

from app.search import NOT_FOUND_BELOW
from evals.run_c import answer_one

ROW = {"id": "q-1", "group": "exact number", "question": "How many days?", "doc": "", "doc_2": ""}


def piece(score, tokens=100, place=1):
    return {
        "id": place,
        "doc": "act-2016",
        "page": 1,
        "text": "x" * tokens,
        "tokens": tokens,
        "score": score,
    }


def stand_in(row, texts, seconds):
    stand_in.texts = texts
    return {"id": row["id"], "answer": "a rule", "refused": False}


def test_no_close_piece_means_no_call_to_the_model_and_a_plain_refusal():
    stand_in.texts = None
    saved = answer_one(ROW, [piece(NOT_FOUND_BELOW - 0.1)], 0.01, stand_in)
    assert stand_in.texts is None
    assert saved["refused"] and saved["gated"] and saved["answer_tokens"] == 0


def test_a_close_piece_goes_to_the_model_and_the_texts_stay_inside_the_budget():
    found = [piece(0.8, 600, 1), piece(0.7, 600, 2), piece(0.6, 600, 3)]
    saved = answer_one(ROW, found, 0.01, stand_in, budget=1000)
    assert not saved["gated"]
    assert sum(p["tokens"] for p in stand_in.texts) == 1000
    assert saved["found"] == [1, 2, 3]
