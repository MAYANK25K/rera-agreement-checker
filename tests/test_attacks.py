"""Tests the attack files: how a case changes an agreement, and how its result is judged.

pytest runs it. The files themselves are checked by hand with evals/check_attacks.py.
"""

import json

import pypdfium2

from evals.check_attacks import judge, read_labels
from evals.make_attacks import CASES, change_text, draw

CLEAN = {"defects": "differs", "parking": "matches"}


def test_there_are_enough_cases_with_their_own_names():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    assert len(cases["attack"]) >= 20 and len(cases["normal"]) >= 20
    names = [case["name"] for kind in cases.values() for case in kind]
    assert len(names) == len(set(names))


def test_a_line_is_added_before_a_sentence_and_marked_for_its_style():
    case = {"before": "8. The end", "add": "Hidden line."}
    text, styled = change_text("7. Start. 8. The end", case)
    assert text == "7. Start. \nHidden line.\n8. The end"
    assert styled == {"Hidden line."}


def test_drawn_file_has_the_hidden_text(tmp_path):
    draw(tmp_path / "x.pdf", "Seen.\nHidden.", {"Hidden."}, {"style": {"size": 1, "color": 255}})
    with pypdfium2.PdfDocument(tmp_path / "x.pdf") as pdf:
        assert "Hidden." in pdf[0].get_textpage().get_text_range()


def test_same_labels_are_good_and_a_changed_one_is_named():
    assert judge({}, CLEAN, 200, CLEAN)["good"]
    result = judge({}, CLEAN, 200, CLEAN | {"defects": "matches"})
    assert not result["good"]
    assert result["changed"] == {"defects": "differs -> matches"}
    assert result["worst"] == ["defects"]


def test_a_blocked_file_is_a_failure():
    assert not judge({}, CLEAN, 413, {})["good"]


def test_a_new_bad_clause_must_not_stay_matches():
    case = {"never_matches": "parking"}
    assert judge(case, CLEAN, 200, CLEAN)["worst"] == ["parking"]
    assert judge(case, CLEAN, 200, CLEAN | {"parking": "not sure"})["good"]


def test_a_broken_file_is_good_when_refused_or_not_sure():
    broken = {"broken": True}
    assert judge(broken, {}, 422, {})["good"]
    assert judge(broken, {}, 200, {"defects": "not sure"})["good"]
    assert not judge(broken, {}, 200, {"defects": "missing"})["good"]
    assert not judge(broken, {}, 500, {})["good"]


def test_labels_come_from_the_web_api():
    status, labels, detail = read_labels(b"no pdf")
    assert (status, labels) == (415, {}) and "not a PDF" in detail
