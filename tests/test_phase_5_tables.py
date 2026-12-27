"""Checks the small helpers that write the phase 5 tables of the README."""

from evals.phase_5_tables import time_line


def test_the_time_line_uses_only_the_one_at_a_time_run_and_names_how_many_questions():
    times = {
        "questions": ["a", "b"],
        "note": "one question at a time, laptop on the charger",
        "seconds": {"3": {"median": 5.1}, "8": {"median": 5.8}},
    }
    line = time_line(times, reranker_median=1.36)
    assert "2 questions" in line
    assert "3 pieces 5.1 s" in line and "8 pieces 5.8 s" in line
    assert "1.36" in line
