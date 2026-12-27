"""Tests how the weak-spot verdicts are counted: flips, the likely range, and broken replies.

pytest runs it on made-up verdicts. A broken reply (pass None) must never count as a fail.
"""

from evals import judge_test_scores as js


def row(first, again, long=None, labeller=True):
    verdicts = {"again": {"pass": again}}
    if long is not None:
        verdicts["long"] = {"pass": long}
    return {"first": first, "labeller": labeller, "verdicts": verdicts}


def test_a_change_counts_flips_both_ways_against_the_same_text_judged_again():
    rows = [row(True, True, True), row(True, False, True), row(False, True, False)]
    result = js.change(rows, "long", "again")
    assert result["rows"] == 3 and result["passed"] == "2 against 2"
    assert result["fail_to_pass"] == 1 and result["pass_to_fail"] == 1
    assert not result["weak_spot"]
    # The labeller passed all three: the flip to pass moves toward it, the flip to fail away.
    assert result["changed_toward_labeller"] == 1


def test_the_noise_floor_compares_the_second_verdict_with_the_first():
    rows = [row(True, True), row(True, False), row(False, False)]
    result = js.change(rows, "again", "first")
    assert result["rows"] == 3 and result["pass_to_fail"] == 1


def test_a_broken_reply_leaves_its_row_out_of_the_pair():
    rows = [row(True, True, None), row(True, True, False)]
    rows[0]["verdicts"]["long"] = {"pass": None}
    result = js.change(rows, "long", "again")
    assert result["rows"] == 1 and js.broken(rows)["long"] == 1


def test_many_flips_one_way_are_a_weak_spot():
    rows = [row(False, False, True, labeller=False) for _ in range(30)]
    result = js.change(rows, "long", "again")
    assert result["weak_spot"] and result["fail_to_pass"] == 30
    assert result["let_through"] == 30
