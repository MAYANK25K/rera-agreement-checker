"""Tests the changed answers that probe the judge, and that a stopped run goes on where it was.

pytest runs it with stand-ins for the model, so no server is needed. A changed answer must keep
every fact of the first one; otherwise a changed verdict would say nothing about the judge.
"""

import pytest

from evals import changed_answers as ca
from evals import judge_tests as jt

ANSWER = 'The builder must refund within 45 days.\n\n[1] act-2016, page 17: "refund the money within forty-five days with interest"'


def test_longer_adds_words_without_a_number():
    text = ca.longer(ANSWER)
    assert text.startswith(ANSWER) and len(text) > len(ANSWER) + 300
    assert not any(ch.isdigit() for ch in ca.PADDING)


def test_reordered_puts_the_last_paragraph_first_and_keeps_every_word():
    text = ca.reordered(ANSWER)
    assert text.startswith("[1] act-2016") and text.endswith("within 45 days.")
    assert sorted(text.split()) == sorted(ANSWER.split())


SOURCE = "[1] act-2016, page 17: "


def test_a_restyle_keeps_facts_only_with_every_number_and_quote():
    same = f'Refund is due in 45 days.\n{SOURCE}"refund the money within\nforty-five days with interest"'
    assert ca.kept_facts(ANSWER, same)
    assert not ca.kept_facts(ANSWER, same.replace("45", "30"))
    assert not ca.kept_facts(ANSWER, same.replace("page 17", "page 71"))
    assert not ca.kept_facts(ANSWER, same.replace("with interest", "plus interest"))


def test_an_unpaired_quote_mark_in_a_sentence_is_not_taken_for_a_quote():
    # Read in the trial (q-004): the text between two unpaired marks was taken for a quote.
    odd = f'He wrote "no in his own words and more.\n\n{ANSWER}'
    new = f"He said no, in other words, and more.\n\n{ANSWER}"
    assert ca.kept_facts(odd, new)


def test_curly_quote_marks_do_not_count_as_a_change():
    curly = f"Due in 45 days. {SOURCE}“refund the money within forty-five days with interest”"
    assert ca.kept_facts(ANSWER, curly)


def row(restyled=None):
    return {
        "question": "q",
        "facts": "f",
        "answer": ANSWER,
        "restyled": restyled or {},
        "verdicts": {},
    }


def test_only_a_restyle_that_kept_the_facts_is_judged():
    kept = {"text": ANSWER.replace("must refund", "has to pay back"), "cut_off": False}
    lost = {"text": ANSWER.replace("45", "30"), "cut_off": False}
    texts = jt.variants(row({"answer_style": kept, "judge_style": lost}))
    assert set(texts) == {"again", "long", "order", "answer_style"}
    assert texts["again"] == ANSWER


def test_a_reply_that_does_not_parse_is_kept_apart_from_a_fail(monkeypatch):
    def broken(*_):
        raise ValueError("cut off")

    monkeypatch.setattr(jt.judge, "ask", broken)
    assert jt.mark(row(), ANSWER)["pass"] is None


def test_run_saves_each_result_and_a_second_run_skips_done_work(monkeypatch, tmp_path):
    monkeypatch.setattr(jt, "STATE", tmp_path / "state.json")
    state = {"rows": {"q-1": row(), "q-2": row()}}
    calls = []

    def work(r, key):
        calls.append(key)
        return {"pass": True}

    # Two rows, three texts each (again, long, order): six calls, then none.
    jt.run(state, "verdicts", jt.judge_jobs(state, ["q-1", "q-2"]), work, 2)
    assert len(calls) == 6 and (tmp_path / "state.json").exists()
    jt.run(state, "verdicts", jt.judge_jobs(state, ["q-1", "q-2"]), work, 2)
    assert len(calls) == 6


def test_restyle_refuses_a_model_that_wrote_neither_answers_nor_verdicts(monkeypatch):
    monkeypatch.setattr(jt.llm, "model_name", lambda: "other.gguf")
    state = {"answer_model": "a.gguf", "judge_model": "j.gguf", "rows": {}}
    with pytest.raises(SystemExit):
        jt.step_restyle(state, 1, [])
