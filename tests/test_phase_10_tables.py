"""Tests the phase 10 part of the README and the two result lines in docs/fixes.md.

pytest runs it with small fake answers, so it needs no model. A run without a file, or a file that the
judge has not marked yet, must say "not run yet" and never show a guess.
"""

import pytest

from evals import fill_readme
from evals import phase_10_runs as runs


def answers(passed, seconds=10.0):
    rows = [
        {
            "id": f"q-{n}",
            "group": "two documents",
            "verdict": {"pass": ok},
            "refused": False,
            "quote_reached": True,
            "answer_seconds": seconds,
            "searches": [],
            "steps": [{"reply": {}}],
        }
        for n, ok in enumerate(passed)
    ]
    return {"rows": rows}


@pytest.fixture
def six_questions(monkeypatch):
    asked = [{"id": f"q-{n}"} for n in range(6)]
    monkeypatch.setattr("evals.compare_agent.questions", lambda: asked)


def test_runs_without_a_file_say_so():
    assert "not run yet" in runs.agent_row(None, None)
    assert "not run yet" in runs.agent_text(None, answers([True]))
    assert "not run yet" in runs.stop_text(answers([True]), None)


def test_a_file_without_verdicts_is_not_a_result(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "RESULTS", tmp_path)
    assert runs.judged("a.json") is None
    (tmp_path / "a.json").write_text('{"rows": [{"id": "q-1"}]}', encoding="utf-8")
    assert runs.judged("a.json") is None
    (tmp_path / "a.json").write_text('{"rows": [{"verdict": {"pass": true}}]}', encoding="utf-8")
    assert runs.judged("a.json")


def test_the_agent_is_kept_only_by_the_rule(six_questions):
    old, better = answers([False] * 6), answers([True] * 6)
    assert runs.agent_row(old, better).endswith("| 0 of 6 | 6 of 6 | 100.0 to 100.0 | kept |")
    assert "removed" in runs.agent_row(old, old)
    slow = runs.agent_text(old, answers([True] * 6, seconds=21.0))
    assert "median seconds 10.0 to 21.0" in slow
    assert "not met: at most twice the time" in slow


def test_the_stop_shows_both_counts_and_what_the_gate_says():
    old, new = answers([True] * 6), answers([True, True, True, False, False, False])
    text = runs.stop_text(old, new)
    assert "right answers 6/6 to 3/6" in text and "confident and wrong 0/6 to 3/6" in text
    assert "two documents: 3 right answers lost" in text
    assert "the score gate finds nothing worse" in runs.stop_text(old, old)


def test_a_search_way_needs_more_than_luck():
    way = {"gap": [0.0204, 0.1326], "more_than_luck": False}
    assert runs.row("x", "y", 72, 79, way["gap"], False) == (
        "| x | y | 72 | 79 | 2.0 to 13.3 | removed |"
    )


def test_fixes_have_todays_numbers():
    text = fill_readme.FIXES.read_text(encoding="utf-8")
    assert fill_readme.fill_fixes(text) == text
