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


def test_coverage_counts_the_drawn_rows_that_got_a_score_and_names_empty_groups():
    rows = {
        "q-1": {"group": "trick", "scores": {"faithfulness": {"value": None, "error": "X"}}},
        "q-2": {"group": "trick", "scores": {}},
        "q-3": {"group": "hinglish", "scores": {}},
        "q-4": {"group": "exact number", "scores": {"context_recall": {"value": 1.0}}},
    }
    scores = {"rows": rows, "sample": {"ids": ["q-1", "q-2", "q-3"]}}
    assert rc.coverage(scores) == {"drawn": 3, "reached": 1, "groups_without_scores": ["hinglish"]}


def test_label_parts_sent_checks_each_source_of_the_label_on_its_own():
    label = {"doc": "act", "page": "8", "quote": "only in proportion to the percentage"}
    label |= {"doc_2": "rules", "page_2": "97", "quote_2": "certified by an engineer"}
    pieces = {
        1: {
            "doc": "rules",
            "page": 96,
            "last_page": 97,
            "text": "... certified by an engineer, an",
        },
        2: {"doc": "act", "page": 9, "text": "only in proportion to the percentage"},
    }
    row = {"texts": [{"id": 1}, {"id": 2}]}
    assert rc.label_parts_sent(row, label, pieces) == [False, True]


def test_why_summary_says_whether_the_steps_give_the_saved_score():
    steps = {
        "faithfulness": [{"statement": "Sixty days.", "verdict": 1}] * 1
        + [{"statement": "See text [1].", "verdict": 0}] * 6,
        "factual correctness": {
            "answer claims against the facts": [{"statement": "a", "verdict": 0}],
            "fact claims against the answer": [{"statement": "b", "verdict": 1}],
        },
    }
    saved = {"faithfulness": {"value": 1 / 7}, "factual_correctness": {"value": 0.0}}
    summary = rc.why_summary({"q-6": steps}, {"rows": {"q-6": {"scores": saved}}})
    assert summary["q-6"]["same_as_saved"] is True
    assert summary["q-6"]["not_in_clauses_about_form"] == 6
    saved["factual_correctness"]["value"] = 1.0
    assert (
        rc.why_summary({"q-6": steps}, {"rows": {"q-6": {"scores": saved}}})["q-6"]["same_as_saved"]
        is False
    )


def test_kappa_is_zero_for_one_kind_of_mark_on_one_side_and_none_when_both_give_one():
    # Ragas passes both, ours passes one: chance agreement 0.5, seen 0.5, kappa 0.
    assert rc.side_by_side({"q-1": pair(True, 1.0), "q-2": pair(False, 1.0)})["kappa"] == 0.0
    # Ours pass 11 of 12, Ragas passes none: the sum gives -0.0, which must be shown as 0.0.
    rows = {f"q-{n}": pair(n > 1, 0.5) for n in range(1, 13)}
    assert str(rc.side_by_side(rows)["kappa"]) == "0.0"
    # Both pass everything: chance agreement is 1, so kappa has no value.
    assert rc.side_by_side({"q-1": pair(True, 1.0), "q-2": pair(True, 1.0)})["kappa"] is None
