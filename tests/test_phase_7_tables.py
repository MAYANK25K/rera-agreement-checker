"""Tests the phase 7 README part: the table of measures and the two rules written before the judge.

pytest runs it on made-up scores. Each rule must say "removed" as soon as one of its parts fails,
so a rule can never be bent after the judge has spoken.
"""

from evals.phase_7_tables import measures_table, proof_rule, search_rule


def scores(right, wrong, refused):
    return {
        "right": f"{right}/110",
        "confident_and_wrong": wrong,
        "refused_and_should_not": refused,
    }


def rows(right):
    return [{"id": f"q-{n:03}", "verdict": {"pass": n < right}} for n in range(110)]


def test_the_proof_rule_needs_all_three_parts():
    old = scores(76, 32, "5/100")
    assert proof_rule(old, scores(74, 20, "8/100"), rows(76), rows(74)).endswith("so kept.")
    # As many confident wrong answers as before, too many refusals, or far fewer right: removed.
    assert proof_rule(old, scores(76, 32, "8/100"), rows(76), rows(76)).endswith("so removed.")
    assert proof_rule(old, scores(76, 20, "11/100"), rows(76), rows(76)).endswith("so removed.")
    assert proof_rule(old, scores(50, 20, "8/100"), rows(76), rows(50)).endswith("so removed.")


def test_the_second_search_must_win_without_more_confident_wrong_answers():
    proof = scores(70, 25, "8/100")
    assert search_rule(proof, scores(71, 25, "8/100")).endswith("so kept.")
    assert search_rule(proof, scores(70, 20, "8/100")).endswith("so removed.")
    assert search_rule(proof, scores(72, 26, "8/100")).endswith("so removed.")


def test_the_table_has_one_column_per_file_and_waits_for_missing_ones():
    files = {"a.json": scores(76, 32, "5/100") | {"not_sure": 0}}
    lines = measures_table(files, {"a.json": "Phase 5", "b.json": "Later"})
    assert lines[0] == "| Measure | Phase 5 |"
    assert "| Right answers (judge) | 76/110 |" in lines
    assert "not marked by the judge yet: Later" in lines[-1]
