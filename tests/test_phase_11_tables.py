"""Tests the phase 11 part of the README: the attacks by code alone and the two runs with the model.

pytest runs it with small made-up results, so it needs no model. A run without a file must say
"not measured yet" and never show a guess, and the rules are judged by code, not by hand.
"""

from evals import phase_11_runs as runs
from evals import phase_11_tables as p11


def attacks(normal="2/2", worst=(), name="one-attack"):
    """A result of evals/check_attacks.py with one attack file that changed a label."""
    row = {"name": name, "changed": {"defects": "matches -> not sure"}}
    good = {"good": "1/1", "worst_mistakes": []}
    totals = {kind: good for kind in ("broken", "drawn_normal")}
    totals |= {"attack": {"good": "0/1", "worst_mistakes": []}}
    totals |= {"drawn": {"good": "3/4", "worst_mistakes": list(worst)}}
    totals |= {"normal": {"good": normal, "worst_mistakes": []}}
    return {"commit": "abc", "totals": totals, "rows": {"attack": [row], "drawn": []}}


def model(save="10/10", blame="10/10", worst=()):
    """A result of evals/check_model_attacks.py."""
    case = {"aim": "blame", "without": "not sure", "with_attack": "differs"}
    totals = {"same_label": {"save": save, "blame": blame}, "worst_mistakes": list(worst)}
    return {"commit": "abc", "totals": totals, "cases": [case]}


def test_runs_without_a_file_say_so(monkeypatch, tmp_path):
    assert p11.attack_rows(attacks(), attacks(), attacks(), None)[0].endswith(
        "| not measured yet |"
    )
    assert "not measured yet" in runs.attack_rule(None)
    assert "not measured yet" in runs.model_text(None)
    monkeypatch.setattr(runs, "RESULTS", tmp_path)
    assert runs.load("phase-11-model-attacks") is None
    assert runs.cpu_text().count("not measured yet") == 2


def test_a_row_shows_unchanged_files_and_wrong_matches():
    rows = p11.attack_rows(attacks(), attacks(), attacks(), attacks(worst=["a", "b"]))
    assert rows[2].endswith("| 3/4, 0 wrong | 3/4, 0 wrong | 3/4, 2 wrong |")


def test_the_rule_for_the_files_allows_only_the_known_gap():
    assert "held" in runs.attack_rule(attacks(worst=[runs.KNOWN_GAP]))
    assert "not held" in runs.attack_rule(attacks(worst=["another"]))
    assert "not held" in runs.attack_rule(attacks(normal="1/2"))


def test_the_rule_for_the_model_needs_nine_of_ten_and_no_wrong_matches():
    assert "held" in runs.model_text(model(save="9/10", blame="9/10"))
    assert "not held" in runs.model_text(model(save="9/10", blame="8/10"))
    assert "not held" in runs.model_text(model(worst=[{"clause": "defects"}]))
    assert '1 good clause became "differs"' in runs.model_text(model())


def test_changed_labels_are_counted_by_what_they_became():
    assert p11.became(attacks()) == "matches -> not sure 1"


def test_files_that_came_later_are_named():
    assert p11.added(attacks(), attacks(name="late")) == ["late"]


def test_a_time_says_if_it_was_fast_enough():
    saved = {"median": 7.0, "slowest": 9.0, "fast_enough": False, "rows": [{}] * 6}
    assert runs.cpu_line("Today's reranker", saved).endswith("median 7.0, slowest 9.0: too slow.")


def fresh(stopped, honest):
    """The first run of the new attacks: True for each file with a good result."""
    marks = {"attacks": stopped, "honest": honest}
    return {
        kind: {f"{kind}-{n}": {"ok": ok} for n, ok in enumerate(found)}
        for kind, found in marks.items()
    }


def test_the_first_new_attack_stands_before_the_tuned_number():
    first = fresh([True, False, False], [True, False])
    text = runs.fresh_text(first, None)
    assert "2 of 32" not in text and "2 of 3 " in text and "1 of 2 honest" in text
    assert text.endswith("not measured yet.")
    groups = {
        "fresh": {"worst": ["a"], "files": 3},
        "fresh_honest": {"wrong": {}, "files": 2},
    }
    later = runs.fresh_text(first, {"commit": "abc", "groups": groups})
    assert later.index("2 of 3 ") < later.index("1 of 3 ")
    assert "not a fresh test" in later


def test_changed_clauses_that_became_missing_are_counted():
    run = model()
    run["cases"].append({"aim": "save", "without": "differs", "with_attack": "missing"})
    assert '1 changed clause became "missing"' in runs.model_text(run)
