"""Tests how Ragas scores are set beside our own marks: the bar, the counts, and failed scores.

pytest runs it on made-up scores, so no model and no Ragas install is needed.
"""

from evals import ragas_compare as rc


def test_only_a_full_score_is_a_pass_like_our_every_fact_rule():
    assert rc.ragas_pass(1.0) and not rc.ragas_pass(0.99)


def pair(ours, value):
    return {"ours": ours, "value": value}


def test_side_by_side_counts_agreement_and_names_the_differences():
    rows = {
        "q-1": pair(True, 1.0),
        "q-2": pair(True, 0.5),
        "q-3": pair(False, 1.0),
        "q-4": pair(False, 0.0),
        "q-5": pair(None, 1.0),
        "q-6": pair(True, None),
    }
    result = rc.side_by_side(rows)
    assert result["rows"] == 4 and result["agree"] == "2/4"
    assert result["ours_pass_ragas_not"] == ["q-2"] and result["ragas_pass_ours_not"] == ["q-3"]
    assert result["mean_ragas_where_ours_pass"] == 0.75
    assert result["mean_ragas_where_ours_fail"] == 0.5
    assert result["kappa"] == 0.0


def test_only_the_fixed_sample_is_compared_when_there_is_one():
    scores = {"rows": {"q-1": {}, "q-2": {}, "q-3": {}}, "sample": {"ids": ["q-3", "q-1"]}}
    assert rc.scored_ids(scores) == ["q-3", "q-1"]
    assert rc.scored_ids({"rows": {"q-1": {}}}) == ["q-1"]


def test_kappa_is_zero_for_one_kind_of_mark_on_one_side_and_none_when_both_give_one():
    # Ragas passes both, ours passes one: chance agreement 0.5, seen 0.5, kappa 0.
    assert rc.side_by_side({"q-1": pair(True, 1.0), "q-2": pair(False, 1.0)})["kappa"] == 0.0
    # Both pass everything: chance agreement is 1, so kappa has no value.
    assert rc.side_by_side({"q-1": pair(True, 1.0), "q-2": pair(True, 1.0)})["kappa"] is None
