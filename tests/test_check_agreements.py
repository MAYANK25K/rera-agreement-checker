"""Tests the scores of the agreement check, and the check itself on the made agreements.

pytest runs it. The made agreements are in Git, so a change of a rule that calls a changed clause
fine is found here at once.
"""

from evals import check_agreements as c


def row(expected, label, clause="defects"):
    return {"clause": clause, "expected": expected, "label": label, "sure": "yes"}


def test_only_fine_for_a_changed_or_lost_clause_is_the_worst_mistake():
    rows = [
        row("differs", "matches"),
        row("missing", "matches"),
        row("not sure", "matches"),
        row("differs", "not sure"),
        row("matches", "differs"),
        row("matches", "matches"),
    ]
    totals = c.totals(rows)
    assert (totals["worst_mistakes"], totals["not_sure"], totals["right"]) == (2, 1, "1/6")
    assert totals["worst_mistake_cases"] == rows[:2]


def test_missing_files_are_skipped_and_named(tmp_path):
    result = c.check_set(tmp_path, [{"agreement": "public-01", "clause": "defects"}])
    assert result == {"totals": None, "skipped": ["public-01"], "rows": []}


def test_no_changed_clause_of_the_made_agreements_is_called_fine():
    made = c.check_set(c.FOLDER / "made", c.read_rows(c.FOLDER / "made.csv"))
    assert made["totals"]["worst_mistake_cases"] == []
    # Every quote must have its page, or the reader cannot find it.
    assert all(r["page"] for r in made["rows"] if r["quote"])
