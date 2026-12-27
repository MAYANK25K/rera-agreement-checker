"""Tests for the scores of phase 7: the check of the quotes by a judge, and old against new.

pytest runs it. A fake judge stands in for the model.
"""

from evals import judge_quotes
from evals.trust_scores import compare, file_scores

RULE = "the promoter shall refund the amount within thirty days"
PIECES = {1: {"id": 1, "doc": "act-2016", "page": 15, "text": f"18. {RULE}."}}


def row(i, passed, answer=f'Within thirty days [1]. [1] "{RULE}"', refused=False, group="trick"):
    more = {"texts": [{"id": 1}], "quote_reached": True, "verdict": {"pass": passed}}
    return {"id": i, "group": group, "question": "?", "answer": answer, "refused": refused} | more


def test_the_judge_reads_only_real_quotes(monkeypatch):
    seen = []
    monkeypatch.setattr(judge_quotes, "ask", lambda *a: seen.append(a) or {"pass": True})
    rows = [
        row("q-1", True),
        row("q-2", True, answer='Never [1]. "the buyer may keep the flat for ever" [1]'),
        row("q-3", False, refused=True),
    ]
    marks = [judge_quotes.support(r, PIECES, []) for r in rows]
    assert [quotes for _, _, quotes in seen] == [[RULE]]
    # No real quote: code decides. A refusal has nothing to support.
    assert [m and m["pass"] for m in marks] == [True, False, None]


def test_scores_of_one_file():
    rows = [
        row("q-1", True) | {"support": {"pass": True}},
        row("q-2", False) | {"support": {"pass": False}},
        row("q-3", False, answer="x", refused=True) | {"support": None, "status": "not sure"},
        row("q-4", True, answer="x", refused=True, group="not in the documents"),
    ]
    scores = file_scores({"rows": rows}, PIECES, [])
    assert scores["right"] == "2/4"
    assert scores["confident_and_wrong"] == 1
    assert scores["quotes_support_the_answer"] == "1/2"
    assert scores["refused_and_should"] == "1/1"
    assert scores["refused_and_should_not"] == "1/3"
    assert scores["not_sure"] == 1


def test_two_files_are_compared_question_by_question():
    old = {"rows": [row("q-1", True), row("q-2", False), row("q-3", False)]}
    new = {"rows": [row("q-3", True), row("q-1", False), row("q-2", True)]}
    result = compare(old, new)
    assert (result["won"], result["lost"]) == (["q-2", "q-3"], ["q-1"])
    assert result["net_by_group"] == {"trick": 1}


def test_a_judge_reply_that_was_cut_off_is_a_fail_and_not_a_crash(monkeypatch):
    monkeypatch.setattr(judge_quotes.llm, "chat", lambda *_, **__: ('{"reason": "The', {}))
    assert judge_quotes.ask("Fee?", "Rs 5", ["the fee is"])["pass"] is False
