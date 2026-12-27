"""Tests for the checked answer: its proof, the quote check, one more try, and the second search.

pytest runs it. A fake model gives prepared replies in order, and a fake search gives prepared
clauses, so the tests show what the code does with good and bad replies. No server is needed.
"""

import json

import pytest

from app import checked
from app.answer import refused
from app.answer_form import LAWYER, form_schema

REFUND = "the promoter shall refund the amount within thirty days"
RATE = "the rate of interest shall be the lending rate plus two percent"
CLAUSES = [
    {"id": 1, "doc": "act-2016", "page": 15, "text": f"18. (1) {REFUND}."},
    {"id": 2, "doc": "act-2016", "page": 16, "text": "19. The allottee shall pay on time."},
]
NEW = [{"id": 3, "doc": "rules-2017", "page": 109, "text": f"18. {RATE}."}, CLAUSES[0]]
FREE = "Within thirty days [1]."
NONE = "I did not find this."


def form(*quotes, fit=True):
    return {"quotes": [{"clause": n, "quote": q} for n, q in quotes], "clauses_fit": fit}


def whole(*quotes, answer=FREE):
    """The form of the second try, which holds the answer too."""
    return form(*quotes) | {"answer": answer, "not_found": False}


@pytest.fixture
def model(monkeypatch):
    """Give the replies; the fake returns them one by one and keeps what it was asked."""
    asked = []

    def start(*replies):
        waiting = [r if isinstance(r, str) else json.dumps(r) for r in replies]

        def chat(messages, **_):
            asked.append(messages)
            return waiting.pop(0), {"prompt_tokens": 10, "completion_tokens": 5}

        monkeypatch.setattr(checked, "chat", chat)
        return asked

    return start


def test_a_real_quote_goes_out_with_its_source(model):
    asked = model(f"{FREE} {LAWYER}", form((1, REFUND)))
    result = checked.checked_answer("How fast is the refund?", CLAUSES)
    assert result["status"] == "answered"
    assert result["answer"].count(LAWYER) == 1
    assert f'[1] act-2016, page 15: "{REFUND}"' in result["answer"]
    assert result["answer"].endswith("A lawyer must confirm.")
    assert len(asked) == 2


def test_a_changed_quote_gets_one_more_try(model):
    asked = model(FREE, form((1, REFUND.replace("thirty", "sixty"))), whole((1, REFUND)))
    result = checked.checked_answer("How fast is the refund?", CLAUSES)
    assert result["status"] == "answered"
    assert "within sixty days" in asked[2][-1]["content"]


def test_a_changed_quote_inside_the_answer_is_caught_too(model):
    # The form is right, but the user would read the wrong words in the answer itself.
    bad = f'The rule says: "{REFUND.replace("thirty", "sixty")}" [1].'
    asked = model(bad, form((1, REFUND)), whole((1, REFUND)))
    result = checked.checked_answer("How fast is the refund?", CLAUSES)
    assert "within sixty days" in asked[2][-1]["content"]
    assert "sixty" not in result["answer"]


@pytest.mark.parametrize(
    "bad",
    [
        form((1, REFUND.replace("thirty", "sixty"))),
        form(),  # an answer without any quote
        form((1, REFUND), (1, "the buyer may keep the flat for ever")),  # one of two is not real
        '{"quotes": [{"clause": 1, "quo',  # cut off in the middle
    ],
)
def test_two_bad_forms_end_in_not_sure(model, bad):
    again = bad if isinstance(bad, str) else bad | {"answer": FREE, "not_found": False}
    asked = model(FREE, bad, again)
    result = checked.checked_answer("How fast is the refund?", CLAUSES)
    assert result["status"] == "not sure"
    assert result["answer"] == checked.NOT_SURE
    assert len(asked) == 3


@pytest.mark.parametrize("number", [2, 9])
def test_real_words_under_a_wrong_number_get_the_right_one(model, number):
    asked = model(FREE, form((number, REFUND)))
    result = checked.checked_answer("How fast is the refund?", CLAUSES)
    assert f'[1] act-2016, page 15: "{REFUND}"' in result["answer"]
    assert len(asked) == 2


def test_not_found_needs_no_quote(model):
    asked = model(NONE)
    result = checked.checked_answer("What does a sofa cost?", CLAUSES)
    assert result["status"] == "not found"
    assert refused(result["answer"])
    assert len(asked) == 1


def test_clauses_that_do_not_fit_start_a_second_search(model):
    unfit = form((1, REFUND), fit=False)
    model(FREE, unfit, {"search": "rate of interest"}, FREE, form((1, REFUND), (2, RATE)))
    searched = []
    result = checked.checked_answer("Refund rate?", CLAUSES, lambda w: searched.append(w) or NEW)
    assert searched == result["searches"] == ["rate of interest"]
    # Best old piece, best new piece, and no piece twice.
    assert [c["id"] for c in result["clauses"]] == [1, 3]
    assert result["status"] == "answered"


def test_the_search_is_repeated_at_most_two_times(model):
    asked = model(NONE, {"search": "first"}, NONE, {"search": "second"}, NONE)
    result = checked.checked_answer("What does a sofa cost?", CLAUSES, lambda _: NEW)
    assert result["searches"] == ["first", "second"]
    assert result["status"] == "not found"
    # The model sees what was tried, so it does not repeat it.
    assert "first" in asked[3][-1]["content"]


def test_a_repeated_search_line_stops_the_loop(model):
    # In phase 7 the model often sent its first line again, and the same clauses came back.
    asked = model(NONE, {"search": "rate of interest"}, NONE, {"search": "Rate of  interest."})
    searched = []
    result = checked.checked_answer("Refund rate?", CLAUSES, lambda w: searched.append(w) or NEW)
    assert searched == result["searches"] == ["rate of interest"]
    assert result["status"] == "not found"
    assert len(asked) == 4


def test_the_question_itself_is_not_searched_again(model):
    model(NONE, {"search": "refund rate"})
    searched = []
    checked.checked_answer("Refund rate?", CLAUSES, lambda w: searched.append(w) or NEW)
    assert searched == []


def test_without_a_search_the_same_reply_is_final(model):
    asked = model(FREE, form((1, REFUND), fit=False))
    assert checked.checked_answer("Refund rate?", CLAUSES)["status"] == "answered"
    assert len(asked) == 2


def test_every_step_is_kept_with_its_tokens(model):
    model(FREE, form((2, "no such words in any text")), whole((1, REFUND)))
    steps = checked.checked_answer("How fast?", CLAUSES)["steps"]
    assert [s["reply"]["quotes"][0]["clause"] for s in steps] == [2, 1]
    assert sum(s["completion_tokens"] for s in steps) == 15


def test_the_second_try_writes_the_answer_before_the_quotes():
    # With the quotes first, the model left them empty and said "not found" far too often.
    fields = form_schema(8, whole=True)["json_schema"]["schema"]["properties"]
    assert list(fields) == ["answer", "quotes", "clauses_fit", "not_found"]
