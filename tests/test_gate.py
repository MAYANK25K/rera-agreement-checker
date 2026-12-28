"""Tests the score gate: each rule fails on the case it is for, and a fair candidate passes.

pytest runs it with made-up answer rows, so no model and no saved result is needed. The rules are
the ones in evals/gate.py; the numbers of the real gate are in evals/gate.json.
"""

from evals import gate

GROUPS = ["exact number"] * 40 + ["trick"] * 10 + [gate.OUTSIDE] * 10


def rows(right, refused=None):
    """60 answers: right[n] is the verdict of answer n; refused only for the outside group."""
    refused = refused if refused is not None else [g == gate.OUTSIDE for g in GROUPS]
    return [
        {"id": f"q-{n:03}", "group": g, "verdict": {"pass": r}, "refused": f}
        for n, (g, r, f) in enumerate(zip(GROUPS, right, refused, strict=True))
    ]


BASE = [n % 3 != 0 for n in range(60)]


def test_the_same_answers_pass():
    assert gate.compare(rows(BASE), rows(BASE), most_lost=2) == []


def test_one_fewer_right_answer_is_luck_and_passes():
    one_less = BASE.copy()
    one_less[1] = False
    assert gate.compare(rows(BASE), rows(one_less), most_lost=2) == []


def test_many_fewer_right_answers_fail():
    worse = [False] * 40 + BASE[40:]
    assert any("fewer right answers" in p for p in gate.compare(rows(BASE), rows(worse), 2))


def test_a_group_that_loses_three_fails_even_when_the_rest_gains():
    # trick (places 40 to 49) loses three right answers, exact number gains five.
    changed = BASE.copy()
    for n in (40, 41, 43):
        changed[n] = False
    for n in (0, 3, 6, 9, 12):
        changed[n] = True
    problems = gate.compare(rows(BASE), rows(changed), most_lost=2)
    assert problems == ["trick: 3 right answers lost (at most 2)"]


def test_saying_less_often_that_the_documents_do_not_answer_fails():
    fewer = [g == gate.OUTSIDE for g in GROUPS]
    fewer[59] = False
    problems = gate.compare(rows(BASE), rows(BASE, fewer), most_lost=2)
    assert any("not in the documents" in p for p in problems)


def test_other_questions_fail():
    other = rows(BASE)
    other[0]["id"] = "q-999"
    assert gate.compare(rows(BASE), other, most_lost=2) == [
        "the candidate and the baseline answer other questions"
    ]


def test_a_file_with_line_ends_of_windows_has_the_same_fingerprint(tmp_path):
    (tmp_path / "unix.py").write_bytes(b"a = 1\nb = 2\n")
    (tmp_path / "windows.py").write_bytes(b"a = 1\r\nb = 2\r\n")
    prints = gate.fingerprint(["unix.py", "windows.py"], tmp_path)
    assert prints["unix.py"] == prints["windows.py"]


def test_a_changed_file_on_the_answer_path_makes_the_saved_answers_stale(tmp_path):
    (tmp_path / "answer.py").write_text("x = 1\n", encoding="utf-8")
    saved = gate.fingerprint(["answer.py"], tmp_path)
    (tmp_path / "answer.py").write_text("x = 2\n", encoding="utf-8")
    assert gate.stale_files(saved, tmp_path) == ["answer.py changed since the answers were saved"]


def test_a_prompt_version_that_changed_makes_the_saved_answers_stale():
    saved = {"prompt": ["answer-1", "proof-1"], "judge": {"prompt": "judge-1"}}
    now = {"prompts": ["answer-1", "proof-2"], "judge": "judge-1"}
    assert gate.stale_prompts(saved, now) == [
        "prompts answer-1, proof-2 now, the answers used answer-1, proof-1"
    ]
    # Files before phase 7 saved one prompt as a plain word.
    older = {"prompt": "answer-1", "judge": {"prompt": "judge-1"}}
    assert gate.stale_prompts(older, now) == [
        "prompts answer-1, proof-2 now, the answers used answer-1"
    ]


def test_a_judge_below_the_kappa_floor_or_with_another_prompt_is_not_trusted():
    assert gate.judge_problems({"kappa": 0.5, "judge_prompt": "judge-1"}, 0.379, "judge-1") == []
    assert gate.judge_problems({"kappa": 0.3, "judge_prompt": "judge-1"}, 0.379, "judge-1")
    assert gate.judge_problems({"kappa": 0.5, "judge_prompt": "judge-1"}, 0.379, "judge-2")
