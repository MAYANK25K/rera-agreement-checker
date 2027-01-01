"""Tests the gate of the agreement check: it fails for a lost right label or a new worst mistake.

pytest runs it with a few made-up rows. The real run is a step of its own on GitHub.
"""

import pytest

from evals import agreement_gate as g


def rows(**labels):
    """One agreement; the key says "differs" for each clause."""
    facts = {"agreement": "made-01", "expected": "differs", "sure": "yes"}
    return [facts | {"clause": clause, "label": label} for clause, label in labels.items()]


SAVED = rows(defects="differs", parking="not sure")


def test_the_same_or_a_better_run_passes():
    assert g.compare(SAVED, SAVED) == []
    assert g.compare(SAVED, rows(defects="differs", parking="differs")) == []


def test_a_lost_right_label_fails_and_is_named():
    (found,) = g.compare(SAVED, rows(defects="not sure", parking="not sure"))
    assert "right labels fell from 1 to 0" in found and "made-01 defects" in found


def test_a_new_worst_mistake_fails_even_when_as_many_are_right():
    fresh = rows(defects="matches", parking="differs")
    (found,) = g.compare(SAVED, fresh)
    assert "worst mistakes rose from 0 to 1" in found and "made-01 defects" in found


def test_other_clauses_than_in_the_saved_file_fail():
    assert g.compare(SAVED, SAVED[:1]) == ["the saved file and this run have other clauses"]


def test_a_key_that_changed_since_the_saved_run_fails():
    changed = [row | {"expected": "missing"} for row in SAVED]
    assert g.compare(SAVED, changed) == ["the saved file and this run have other clauses"]


@pytest.mark.parametrize(("found", "code"), [([], 0), (["worse"], 1)])
def test_github_sees_the_result_as_an_exit_code(monkeypatch, found, code):
    monkeypatch.setattr(g, "problems", lambda: found)
    with pytest.raises(SystemExit) as end:
        g.main()
    assert end.value.code == code


def test_the_step_runs_on_github():
    with open(".github/workflows/checks.yml", encoding="utf-8") as file:
        assert "uv run python -m evals.agreement_gate" in file.read()
