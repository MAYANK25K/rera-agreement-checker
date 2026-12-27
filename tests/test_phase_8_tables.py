"""Tests the phase 8 part of the README: numbers come from the result files, missing ones are named.

pytest runs it on made-up results, so no real result file is needed.
"""

from evals import phase_8_hidden_table as p8h
from evals import phase_8_ragas_table as p8r
from evals import phase_8_tables as p8

AGREEMENT = {
    "agree": "82/100",
    "kappa": 0.572,
    "kappa_range": [0.379, 0.738],
    "both_pass": 61,
    "both_fail": 21,
    "judge_too_strict": ["q-1"] * 10,
    "judge_let_through": ["q-2"] * 8,
    "right_by_labeller": "71/100",
    "right_by_judge": "69/100",
}


def test_the_agreement_table_has_the_four_kinds_of_pairs():
    text = "\n".join(p8.agreement_lines(AGREEMENT, {"fact only inside a quote": 9}))
    assert "| Labeller: pass | 61 | 10 |" in text and "| Labeller: fail | 8 | 21 |" in text
    assert "0.572" in text and "0.379 to 0.738" in text
    assert "8 of the 29" in text and "9 fact only inside a quote" in text


def test_a_result_that_does_not_exist_yet_is_named_and_not_guessed():
    assert p8.weak_spot_lines(None) == [
        "Not run yet: the judge has not marked the changed answers."
    ]
    assert p8h.hidden_lines(None, {}, None) == [
        "Not run yet: the hidden set has no judged answers."
    ]


def test_the_weak_spot_table_shows_flips_and_whether_they_move_toward_the_labeller():
    test = {"rows": 97, "passed": "65 against 70", "fail_to_pass": 5, "pass_to_fail": 10}
    test |= {"gap_range": [-0.134, 0.021], "weak_spot": False, "changed_toward_labeller": 9}
    text = "\n".join(p8.weak_spot_lines({"order": test, "broken_replies": {}}))
    assert "| order | 97 | 65 against 70 | 5 | 10 | 9 | -13.4 to 2.1 | no |" in text
    assert "kept apart: 0" in text


def test_the_ragas_table_says_when_only_a_fixed_sample_was_scored():
    part = {"rows": 32, "agree": "20/32", "kappa": 0.3, "mean_ragas_where_ours_pass": 0.9}
    part |= {"mean_ragas_where_ours_fail": 0.5, "ragas_failed": 0}
    c = {"ragas": "0.4.4", "judge_model": "g.gguf", "sample": {"seed": 8, "per_group": 4}}
    c["sample"] |= {"drawn": 32, "reached": 18, "groups_without_scores": ["trick", "hinglish"]}
    text = "\n".join(p8r.ragas_lines(c | {"f against ours": part, "why": None}))
    assert "| f against ours | 32 | 20/32 | 0.3 | 0.9 | 0.5 | 0 |" in text
    assert "4 from each group, seed 8" in text
    assert "after 18 of the 32" in text and "no Ragas score: trick, hinglish" in text


def why_row(**counts):
    row = {"statements": 7, "not_in_clauses": 6, "not_in_clauses_about_form": 6}
    row |= {"answer_claims": 7, "answer_claims_in_facts": 0, "fact_claims_not_in_answer": 0}
    return row | {"faithfulness": 0.14, "factual_correctness": 0.0, "same_as_saved": True} | counts


def test_the_why_lines_count_form_lines_and_empty_tp_from_the_saved_steps():
    why = {"q-6": why_row(), "q-25": why_row(answer_claims_in_facts=2, factual_correctness=1.0)}
    recall = {"ragas_pass_ours_not": ["q-25", "q-49"]}
    recall["part_of_label_quote_sent"] = {"q-25": [False], "q-49": [True]}
    labeller = {"ragas_pass_ours_not": ["q-25"]}
    text = "\n".join(p8r.why_lines(why, recall, labeller))
    assert "| q-6 | 0.14 | 6 of 7 | 6 | 0.0 | 0 of 7 | 0 |" in text
    assert "2 answers" in text and "the saved scores for 2 of the 2" in text
    assert "12 of the 12 statements" in text
    assert "in 1 of the 2 answers tp is 0" in text
    assert "q-25 passed Ragas" in text
    assert "(q-25, q-49)" in text and "In 1 of them" in text


def test_the_why_lines_say_when_the_steps_were_not_made():
    assert p8r.why_lines(None, {}, {}) == ["Not run yet: the inside steps of Ragas were not made."]


def test_a_comparison_line_says_for_both_counts_whether_the_gap_is_more_than_luck():
    share = {"count": "1/2", "range": [0, 1]}
    version = dict.fromkeys(p8.MEASURES, share) | {"name": "X"}
    gap = {"right_gap": 8, "right_range": [1.8, 12.7], "right_proven": True}
    gap |= {"confident_and_wrong_gap": 4, "confident_and_wrong_range": [0.9, 7.3]}
    gap |= {"confident_and_wrong_proven": True}
    r = {"versions": dict.fromkeys(p8.VERSIONS, version), "compared": {}}
    old, new = list(p8.VERSIONS)[:2]
    r["compared"][f"{old} -> {new}"] = gap
    r["judge_against_labeller"] = {"judge": share, "labeller": share, "gap_range": [-10, 6]}
    text = "\n".join(p8.range_lines(r))
    assert "+8 right answers (1.8 to 12.7 points, more than luck)" in text
    assert "+4 confident and wrong (0.9 to 7.3 points, more than luck)" in text


def test_a_range_cell_shows_the_count_and_the_range():
    assert p8.cell({"count": "76/110", "range": [60.9, 77.3]}) == "76/110 (60.9 to 77.3)"


def test_hidden_against_daily_by_group_and_by_measure_side_by_side():
    hidden = {k: "h" for k, _ in p8h.HIDDEN_MEASURES}
    hidden |= {"right": "30/55", "judged": 55, "right_by_group": {"trick": "3/5"}}
    hidden |= {"answered": 55, "not_sure": 2}
    daily = {k: "d" for k, _ in p8h.HIDDEN_MEASURES}
    daily |= {"right": "76/110", "right_by_group": {"trick": "8/10"}}
    text = "\n".join(p8h.hidden_lines(hidden, daily, {"gap_range": [-26.4, 4.5]}))
    assert "| trick | 8/10 | 3/5 |" in text and "| All | 76/110 | 30/55 |" in text
    assert "| Confident and wrong | d | h |" in text and "-26.4 to 4.5" in text
    assert "| Not sure | d | 2/55 |" in text


def test_the_daily_answers_are_counted_by_the_same_code_as_the_hidden_ones():
    row = {"id": "q-1", "group": "trick", "refused": False, "status": "answered"}
    row |= {"quote_reached": True, "searches": [], "verdict": {"pass": True}}
    totals = p8h.daily_totals([row])
    assert totals["right"] == "1/1" and totals["right_when_quote_reached"] == "1/1"
