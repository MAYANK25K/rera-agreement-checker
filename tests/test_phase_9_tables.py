"""Tests the phase 9 part of the README: every number comes from a result file.

pytest runs it with small fake results, so it needs no model and no PDF.
"""

from evals.phase_9_tables import check_lines, worst_lines

TOTALS = {"right": "29/47", "not_sure": 21, "worst_mistakes": 0, "worst_mistake_cases": []}
CODE = {
    "commit": "abc1234",
    "made": {"totals": TOTALS | {"right": "67/72", "not_sure": 7}},
    "public": {"totals": TOTALS},
    "safety": {"passed": {"harmless": "14/14"}, "worst_mistakes": 0},
}
MODEL = {
    "commit": "def5678",
    "model": "some-model.gguf",
    "prompts": ["clause-4"],
    "made": {"with_model": TOTALS | {"right": "67/72"}},
    "public": {"with_model": TOTALS | {"right": "35/47", "not_sure": 14}},
    "reports": {"with_model": TOTALS | {"right": "7/14"}},
    "safety": {"passed": {"harmless": "14/14"}, "worst_mistakes": 0},
}
REVIEW = {
    "commit": "abc1234",
    "review": {"changed": 42, "wrong_matches": 0, "wrong_cases": []},
    "fresh": {
        "changed": 30,
        "wrong_matches": 1,
        "wrong_cases": [{"clause": "defects", "text": "No repair after any alteration."}],
        "harmless": 10,
        "harmless_differs": 0,
    },
}


def test_both_runs_show_their_commit_and_scores():
    text = "\n".join(check_lines(CODE, MODEL))
    for part in ("abc1234", "def5678", "67/72", "29/47", "35/47", "7/14", "some-model.gguf"):
        assert part in text


def test_a_run_without_a_file_says_so():
    assert "not run" in "\n".join(check_lines(CODE, None))


def test_every_wrong_match_of_the_fresh_set_is_listed():
    text = "\n".join(worst_lines(CODE, REVIEW, None))
    assert "1 of 30" in text and "No repair after any alteration." in text
    assert "0 of 42" in text and "0 of 10" in text
    assert "with the model" not in text


def test_the_review_sets_with_the_model_show_their_count():
    text = "\n".join(worst_lines(CODE, REVIEW, REVIEW | {"commit": "def5678"}))
    assert "With the model (def5678): 0 of 42 and 1 of 30" in text
