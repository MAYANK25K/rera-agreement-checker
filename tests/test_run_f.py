"""Tests for the phase 7 answer run: the saved row, and which rows are taken over unchanged.

pytest runs it. A fake answer function stands in for the model, so no server is needed.
"""

from evals import run_f

PIECE = {"id": 7, "doc": "act-2016", "page": 15, "last_page": 15, "text": "the rule", "tokens": 3}
QUESTION = {"id": "q-1", "group": "trick", "question": "Fee?", "doc": "", "doc_2": ""}


def fake_result(status, fit=True):
    reply = {"clauses_fit": fit, "not_found": status == "not found"}
    step = {"reply": reply, "prompt_tokens": 100, "completion_tokens": 20}
    more = {"clauses": [PIECE], "searches": [], "steps": [step, step], "problems": []}
    return {"status": status, "answer": "text"} | more


def test_the_row_has_the_same_fields_as_a_phase_6_row(monkeypatch):
    monkeypatch.setattr(run_f, "checked_answer", lambda *_: fake_result("answered"))
    row = run_f.answer_row(QUESTION, [PIECE], None, {"7": 3})
    old = {"id", "group", "question", "answer", "refused", "search_seconds", "answer_seconds"}
    old |= {"prompt_tokens", "answer_tokens", "texts", "noted", "quote_reached"}
    assert old <= set(row)
    assert row["texts"] == [{"id": 7, "doc": "act-2016", "page": 15, "tokens": 3}]
    assert (row["prompt_tokens"], row["answer_tokens"]) == (200, 40)


def test_not_found_and_not_sure_both_count_as_a_refusal(monkeypatch):
    for status, refused in (("answered", False), ("not found", True), ("not sure", True)):
        monkeypatch.setattr(run_f, "checked_answer", lambda *_, s=status: fake_result(s))
        assert run_f.answer_row(QUESTION, [PIECE], None, {"7": 3})["refused"] is refused


def test_only_rows_whose_clauses_did_not_fit_are_asked_again():
    assert run_f.fitted({"steps": fake_result("answered")["steps"]})
    assert not run_f.fitted({"steps": fake_result("answered", fit=False)["steps"]})
    assert not run_f.fitted({"steps": fake_result("not found")["steps"]})
    assert not run_f.fitted({"id": "a row of phase 6 has no steps"})
    # A form that was cut off never searched, so the second search changes nothing for it.
    assert run_f.fitted({"steps": [{"reply": None}]})


def test_only_rows_with_old_words_are_redone_for_the_swap():
    fee = "subject to a minimum of rupees fifty thousand only and a maximum of rupees ten lakhs;"
    assert run_f.old_words_inside([PIECE, PIECE | {"doc": "rules-2017", "text": fee}])
    assert not run_f.old_words_inside([PIECE])
