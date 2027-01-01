"""Tests the runner for the hidden questions: rows stay hidden, and only totals come out.

pytest runs it with made-up rows in a temporary folder. It never opens evals/hidden. A total that
holds a question, an answer or an id would show the hidden set to everyone who reads the results.
"""

import json

import pytest

from evals import hidden_run as hr

HEAD = "id,group,question,facts,doc,page,quote,sure\n"


def test_questions_get_the_second_source_columns_and_unsure_rows_are_left_out(tmp_path):
    first, second = tmp_path / "a.csv", tmp_path / "b.csv"
    first.write_text(HEAD + "x-1,trick,Q1,F1,act-2016,3,quote one,yes\n", encoding="utf-8")
    second.write_text(HEAD + "x-2,trick,Q2,F2,act-2016,4,quote two,no\n", encoding="utf-8")
    rows, unsure = hr.load_questions([first, second])
    assert [r["id"] for r in rows] == ["x-1"] and unsure == 1
    assert rows[0]["doc_2"] == "" and rows[0]["quote_2"] == ""


def answer(group, refused, reached=True, status="answered"):
    return {
        "group": group,
        "refused": refused,
        "status": status,
        "quote_reached": reached,
        "searches": [],
        "answer": "SECRET ANSWER",
        "question": "SECRET QUESTION",
        "id": "x-9",
    }


def test_totals_count_by_group_and_hold_no_id_question_or_answer():
    state = {
        "unsure_left_out": 0,
        "rows": {
            "x-1": {"done": {"answer": answer("trick", False), "verdict": {"pass": True}}},
            "x-2": {"done": {"answer": answer("trick", False), "verdict": {"pass": False}}},
            "x-3": {"done": {"answer": answer(hr.OUTSIDE, True, None), "verdict": {"pass": None}}},
            "x-4": {"done": {}},
        },
    }
    totals = hr.totals(state)
    assert totals["right"] == "1/2" and totals["broken_verdicts"] == 1
    assert totals["right_by_group"] == {"trick": "1/2"}
    assert totals["confident_and_wrong"] == 1 and totals["answered"] == 3
    assert totals["refused_and_should"] == "1/1" and totals["quote_reached"] == "2/2"
    assert totals["right_when_quote_reached"] == "1/2"
    assert totals["right_when_quote_not_reached"] == "0/0"
    text = json.dumps(totals)
    assert not any(word in text for word in ("x-1", "x-9", "SECRET"))


def test_hidden_rows_stay_in_the_hidden_folder_and_only_totals_go_to_results():
    place = hr.PLACES["hidden"]
    assert place["rows"].parent == hr.HIDDEN
    assert place["totals"].parent == hr.RESULTS


def test_a_judge_reply_that_does_not_parse_is_kept_apart_from_a_fail(monkeypatch):
    def broken(*_):
        raise ValueError("cut off")

    monkeypatch.setattr(hr.judge, "verdict", broken)
    row = {"label": {"facts": "f"}, "done": {"answer": answer("trick", False)}}
    assert hr.safe_verdict(row)["pass"] is None


def test_a_hidden_step_that_crashes_shows_only_the_kind_of_error(monkeypatch, tmp_path):
    rows = tmp_path / "rows.json"
    rows.write_text(json.dumps({"unsure_left_out": 0, "rows": {}}), encoding="utf-8")
    place = {"questions": [], "rows": rows, "totals": tmp_path / "totals.json"}
    monkeypatch.setitem(hr.PLACES, "hidden", place)
    monkeypatch.setattr(hr, "check_model", lambda step: None)

    def crash(*_):
        raise ValueError("SECRET QUESTION")

    monkeypatch.setattr(hr, "step_answers", crash)
    with pytest.raises(SystemExit) as stop:
        hr.main("answers")
    assert "ValueError" in str(stop.value) and "SECRET" not in str(stop.value)


def test_sizes_print_only_the_longest_judge_request(monkeypatch, tmp_path, capsys):
    rows = tmp_path / "rows.json"
    done = {"label": {"facts": "F"}, "done": {"answer": answer("trick", False)}}
    state = {"unsure_left_out": 0, "rows": {"x-1": done, "x-2": {"label": {}, "done": {}}}}
    rows.write_text(json.dumps(state), encoding="utf-8")
    place = {"questions": [], "rows": rows, "totals": tmp_path / "totals.json"}
    monkeypatch.setitem(hr.PLACES, "hidden", place)
    monkeypatch.setattr(hr.llm, "count_tokens", len)
    monkeypatch.setattr(hr, "check_model", lambda step: pytest.fail("sizes needs no model check"))
    hr.main("sizes")
    text = hr.judge.RULES + "SECRET QUESTION" + "F" + "SECRET ANSWER"
    assert capsys.readouterr().out == f"judge: {len(text) + hr.JUDGE_TOKENS + hr.TEMPLATE}\n"
    assert not place["totals"].exists()


def test_each_step_refuses_the_wrong_model(monkeypatch):
    monkeypatch.setattr(hr.llm, "model_name", lambda: "other.gguf")
    with pytest.raises(SystemExit):
        hr.check_model("answers")
    with pytest.raises(SystemExit):
        hr.check_model("judge")


def test_the_last_run_keeps_the_first_hidden_result():
    first, last = hr.PLACES["hidden"], hr.PLACES["final"]
    assert first["questions"] == last["questions"]
    assert first["rows"] != last["rows"] and first["totals"] != last["totals"]
    assert last["rows"].parent == hr.HIDDEN
