"""Tests the data of the demo page: what is picked, how answers are split, and that no number is typed.

pytest runs it on small made-up rows, and once on the saved results in Git. A page of recorded runs
must show the bad cases too, so the rules for picking are tested most.
"""

import json

import pytest

from app.answer_page import last_form
from evals import demo_page, demo_questions, demo_scores
from evals.demo_questions import first_source, outcome, pick_questions, split_answer
from evals.phase_7_tables import load


def clause(label, expected="matches"):
    return {"clause": "defects", "label": label, "expected": expected}


def test_agreements_are_picked_by_the_rule_and_not_by_hand():
    checks = {
        "a": [clause("matches")],
        "b": [clause("missing", "missing")],
        "c": [clause("differs", "differs")],
        "d": [clause("differs", "differs"), clause("not sure"), clause("not sure")],
    }
    assert demo_page.pick_agreements(checks) == ["c", "b", "d"]
    # The worst mistake wins over many small ones, so it can never stay hidden.
    checks["a"] = [clause("matches", "differs")]
    assert demo_page.pick_agreements(checks) == ["c", "b", "a"]


def answer(number, group, passed, refused=False):
    row = {"id": f"q-{number}", "group": group, "refused": refused}
    return row | {"verdict": {"pass": passed, "reason": "why"}}


def test_the_first_question_of_each_group_and_of_each_outcome_is_shown():
    rows = [
        answer(1, "x", True),
        answer(2, "x", True),
        answer(3, "x", False),
        answer(4, "y", True, refused=True),
        answer(5, "y", False, refused=True),
        answer(6, "y", False),
    ]
    assert [row["id"] for row in pick_questions(rows)] == ["q-1", "q-3", "q-4", "q-5"]
    assert outcome(rows[4]) == ("missing", "Refused, wrongly")


def test_an_answer_is_split_into_its_words_and_its_quotes():
    text = (
        'At most 10%.\n\n[1] act-2016, page 14: "not more than ten\nper cent"\n'
        '[8] order-60-2024, page 21 to 22: "a sum"\n\nThis is not legal advice. A lawyer must confirm.'
    )
    words, quotes = split_answer(text)
    assert words == "At most 10%."
    assert [(q["page"], q["quote"]) for q in quotes] == [
        ("14", "not more than ten\nper cent"),
        ("21 to 22", "a sum"),
    ]
    assert quotes[0]["doc_link"].startswith("https://")
    assert split_answer("I did not find this.") == ("I did not find this.", [])


def test_every_quote_of_every_saved_answer_is_found():
    for row in load(demo_questions.ANSWERS)["rows"]:
        if row["status"] == "answered":
            # The last step can be a search line that was not used, and that has no quotes.
            proof = last_form(row["steps"])
            assert len(split_answer(row["answer"])[1]) == len(proof["quotes"]), row["id"]
        else:
            assert first_source(row["answer"]) is None


def test_scores_come_from_the_files_and_a_missing_file_is_named():
    saved = load(demo_scores.CHECKS)
    rows = {row["name"]: row for row in demo_scores.score_rows(load)}
    assert rows["Public blank agreements"]["score"] == saved["public"]["with_model"]["right"]
    ranges = load("phase-8-ranges.json")["versions"][demo_questions.ANSWERS]
    wrong = ranges["confident_and_wrong"]["count"].split("/")[0]
    assert (
        f"{wrong} answers were wrong or not complete" in rows["Questions about the rules"]["weak"]
    )
    empty = {row["name"]: row for row in demo_scores.score_rows(without_phase_8)}
    assert empty["Hidden questions"]["score"] == demo_scores.NOT_YET


def without_phase_8(name):
    return {} if name.startswith(("phase-8", "phase-12")) else load(name)


def test_phase_8_numbers_are_shown_when_the_files_are_there():
    files = {
        "phase-12-hidden.json": {"right": "3/5", "confident_and_wrong": 2},
        "phase-8-agreement.json": {"agree": "8/10", "kappa": 0.5, "judge_let_through": ["q-1"]},
        "phase-8-ranges.json": {
            "versions": {demo_questions.ANSWERS: {"right": {"range": [60.0, 77.3]}}},
        },
    }
    rows = {r["name"]: r for r in demo_scores.score_rows(lambda n: files.get(n) or load(n))}
    assert rows["Hidden questions"]["score"] == "3/5"
    assert rows["The model that marks the answers"]["score"] == "8/10"
    assert "60.0 to 77.3" in rows["Questions about the rules"]["weak"]


def test_the_new_attacks_are_shown_only_when_their_file_is_there():
    def rows(saved):
        files = {demo_scores.FRESH: saved}
        found = demo_scores.score_rows(lambda n: files[n] if n in files else load(n))
        return {row["name"]: row for row in found}

    assert not [name for name in rows({}) if "attack" in name]
    saved = {"attacks": {"a": {"ok": True}, "b": {"ok": False}}, "honest": {"c": {"ok": False}}}
    row = next(row for name, row in rows(saved).items() if "attack" in name)
    assert row["score"] == "1/2"
    assert "1 ended in a wrong" in row["weak"] and "1 of 1 honest" in row["weak"]


def test_old_saved_scores_stop_the_build():
    checks = {"made-01": [clause("matches")]}
    with pytest.raises(SystemExit, match="older than the code"):
        demo_page.stop_if_old(checks, {"right": "0/1"})
    demo_page.stop_if_old(checks, {"right": "1/1"})


def test_the_whole_data_has_only_made_agreements_and_nothing_private():
    data = demo_page.build()
    names = [agreement["name"] for agreement in data["agreements"]]
    assert names and all(name.startswith("made-") for name in names)
    assert {q["word"] for q in data["questions"]} >= {"Right", "Wrong"}
    assert all(
        row["doc_link"].startswith("https://") for a in data["agreements"] for row in a["rows"]
    )


def test_the_page_shows_the_answers_that_the_score_gate_guards():
    gate = demo_page.DATA.parent / "evals" / "gate.json"
    if not gate.exists():
        pytest.skip("the score gate comes with phase 8")
    assert json.loads(gate.read_text(encoding="utf-8"))["candidate"] == demo_questions.ANSWERS
