"""Tests the phase 6 README tables: the seven ways line by line, and the answer table that waits for the judge."""

from evals.phase_6_tables import answer_numbers, decision_line, way_line


def test_way_line_names_gap_and_counts():
    way = {"reached": 53, "reached_in_pool": 77, "gap": [0.0, 0.0714], "won": ["a"] * 3, "lost": []}
    line = way_line("step_back", way, baseline=50)
    assert line == "| step_back | 53 (+3) | 77 | 3 | 0 | 0.0 to 7.1 | not proven |"


def totals(right, old, disagree):
    groups = {"old against new": f"{old}/10", "sources disagree": f"{disagree}/10"}
    return {"totals": {"right": f"{right}/110", "right_by_group": groups}}


def test_decision_keeps_only_when_both_parts_hold():
    phase_5 = totals(76, 7, 4)
    assert decision_line(phase_5, totals(76, 7, 5)).endswith("so kept.")
    # Same total but the two groups not above 11, and a higher sum but a lower total: both removed.
    assert decision_line(phase_5, totals(80, 6, 5)).endswith("so removed.")
    assert decision_line(phase_5, totals(75, 9, 9)).endswith("so removed.")


def test_answer_table_waits_for_the_judge():
    files = {"a.json": {"totals": {"right": "76/110"}}, "b.json": {"totals": {}}}
    assert "not all marked" in answer_numbers(files)[0]
