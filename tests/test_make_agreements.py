"""Tests the script that changes the official agreement and writes the answer key.

pytest runs it. The key is only exact when every change was really made, so an old
sentence that is not found, or is found twice, must stop the script.
"""

import pytest

from evals import make_agreements

TEXT = "7.4 If within five\nyears a defect is found, it is repaired. 8. The end."


def test_change_works_over_a_line_break():
    changed = make_agreements.apply_edit(
        TEXT, {"old": "within five years", "new": "within two years"}
    )
    assert "within two years a defect" in changed


def test_cut_removes_everything_between_two_sentences():
    edit = {"from": "7.4 If within", "to": "it is repaired.", "new": "7.4 Deleted."}
    assert make_agreements.apply_edit(TEXT, edit) == "7.4 Deleted. 8. The end."


@pytest.mark.parametrize("old", ["within nine years", "e"])
def test_change_needs_exactly_one_place(old):
    with pytest.raises(ValueError, match="found"):
        make_agreements.apply_edit(TEXT, {"old": old, "new": "x"})


def test_key_has_one_row_for_each_protected_clause():
    edits = [{"clause": "defects", "label": "differs", "new": "two years", "why": "shorter"}]
    rows = make_agreements.key_rows("made-99", edits, {"defects": "five years", "parking": "No. 5"})
    assert [(row["clause"], row["label"], row["quote"]) for row in rows] == [
        ("defects", "differs", "two years"),
        ("parking", "matches", "No. 5"),
    ]
