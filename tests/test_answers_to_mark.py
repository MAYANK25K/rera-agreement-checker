"""Tests for the file of 100 answers that a labeller marks in phase 8.

pytest runs it on made-up rows. The file must hold the question, the facts and the label quote
next to each answer, and nothing of the judge, because the labeller must not see its verdicts.
"""

from evals import answers_to_mark as mark


def label(n):
    two = {"quote_2": "second words", "doc_2": "faq"} if n == 3 else {"quote_2": "", "doc_2": ""}
    return {"id": f"q-{n:03}", "question": f"Q{n}?", "facts": "f", "quote": "first words"} | two


LABELS = [label(n) for n in range(1, 111)]
ANSWERS = {
    "rows": [
        {"id": f"q-{n:03}", "answer": f"A{n}", "verdict": {"pass": True}, "support": {"pass": 1}}
        for n in range(1, 111)
    ]
}


def test_100_rows_with_the_five_columns_and_no_verdict():
    rows = mark.rows_to_mark(ANSWERS, LABELS)
    assert len(rows) == 100
    assert all(list(r) == ["id", "question", "facts", "quote", "answer"] for r in rows)
    assert not any("True" in str(r.values()) for r in rows)


def test_the_same_seed_gives_the_same_rows_in_question_order():
    first, again = mark.rows_to_mark(ANSWERS, LABELS), mark.rows_to_mark(ANSWERS, LABELS)
    assert first == again
    ids = [r["id"] for r in first]
    assert ids == sorted(ids)


def test_a_second_quote_stands_under_the_first():
    rows = mark.rows_to_mark(ANSWERS, LABELS, count=110)
    assert rows[2]["quote"] == "first words\n\nsecond words"
    assert rows[0]["answer"] == "A1"
