"""Tests for the answer run from a saved order, with a fake model and made-up files.

pytest runs it. No server and no database are needed.
"""

import pytest

from evals import accuracy_answers as aa
from evals import accuracy_rerank, run_f
from evals.compare_rerank import read_json, write_json

NO_LABEL = {"doc": "", "doc_2": "", "group": "trick"}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """A saved order of 20 pieces for two questions, and a model that answers from what it gets."""
    for module in (aa, accuracy_rerank):
        monkeypatch.setattr(module, "RESULTS", tmp_path)
    monkeypatch.setattr(aa, "TOKENS", tmp_path / "tokens.json")
    monkeypatch.setattr(aa.llm, "model_name", lambda: "fake")
    rows = [{"id": i, "question": "Fee?"} | NO_LABEL for i in ("q-2", "q-1")]
    monkeypatch.setattr(aa, "read_rows", lambda _: rows)
    monkeypatch.setattr(run_f, "checked_answer", fake_answer)
    order = {"rows": [{"id": r["id"], "order": list(range(20, 0, -1))} for r in rows]}
    write_json(tmp_path / "order.json", order)
    write_json(tmp_path / "tokens.json", {str(n): n for n in range(1, 21)})
    pieces = [{"id": n, "doc": "act-2016", "page": 1, "text": "rule"} for n in range(1, 21)]
    write_json(tmp_path / "pieces.json", pieces)
    return tmp_path


def fake_answer(question, clauses, search):
    step = {"reply": {"clauses_fit": True}, "prompt_tokens": 9, "completion_tokens": 1}
    more = {"clauses": clauses, "searches": [], "steps": [step], "problems": []}
    return {"status": "answered", "answer": "text"} | more


def test_the_first_pieces_of_the_order_go_to_the_model(folder):
    aa.main("more", "order.json", "12", "2", folder / "pieces.json")
    saved = read_json(folder / "accuracy-answers-more.json")
    assert [r["id"] for r in saved["rows"]] == ["q-1", "q-2"]
    assert [t["id"] for t in saved["rows"][0]["texts"]] == list(range(20, 8, -1))
    assert (saved["keep"], saved["second_search"], saved["workers"]) == (12, None, 2)
    assert saved["totals"]["cut_off_replies"] == 0


def test_a_trial_has_its_own_file_and_a_short_order_is_refused(folder):
    aa.main("more", "order.json", "8", "1", folder / "pieces.json", "no", "1")
    assert len(read_json(folder / "accuracy-answers-more-small.json")["rows"]) == 1
    assert not (folder / "accuracy-answers-more.json").exists()
    write_json(folder / "short.json", {"limit": "3", "rows": []})
    with pytest.raises(SystemExit):
        aa.main("more", "short.json", "8", "1", folder / "pieces.json")


def test_a_stopped_run_goes_on_only_when_it_was_made_the_same_way(tmp_path):
    made = dict.fromkeys(aa.MADE_WITH, "x")
    path = tmp_path / "answers.json"
    assert aa.rows_to_keep(made, path) == []
    aa.write_json(path, made | {"rows": [{"id": "q-1"}]})
    assert aa.rows_to_keep(made, path) == [{"id": "q-1"}]
    assert aa.rows_to_keep(made | {"prompt": "y"}, path) == []
