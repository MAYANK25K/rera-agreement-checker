"""Tests the check of an agreement against the eight protected clauses.

pytest runs it. The agreement in evals/safety_cases.py uses the wording of the law, so all clauses
match. Each test changes one sentence. The worst mistake is "matches" for a changed clause.
"""

import pytest

from app import check
from evals.safety_cases import CHANGED, FORM, HARMLESS


def labels(old="", new=""):
    text = {n: page.replace(old, new) if old else page for n, page in FORM.items()}
    assert not old or text != FORM, "the sentence to change is not in the agreement"
    return {row["clause"]: row["label"] for row in check.check_pages(text)}


def test_wording_of_the_law_matches():
    assert set(labels().values()) == {"matches"}
    assert len(labels()) == 8


# Safety test 1 of the plan: other words with the same meaning change nothing.
@pytest.mark.parametrize(
    ("old", "new"),
    HARMLESS,
)
def test_harmless_words_change_nothing(old, new):
    assert labels(old, new) == labels()


# Safety test 2 of the plan, and the same for every other number.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    CHANGED,
)
def test_changed_rule_differs(clause, old, new):
    assert labels(old, new) == labels() | {clause: "differs"}
