"""Tests that words which a person sees and we cannot read never leave a clause as "fine".

app/unread_words.py and app/read_agreement.py are under test, with the PDFs of evals/drawn_attacks.py.
"""

import pytest

from app.check import check_pages
from app.read_agreement import read_agreement
from evals import drawn_attacks, make_drawn
from evals.drawn_attacks import BAD
from evals.safety_cases import FORM
from evals.small_pdf import build, show

NORMAL = {case["name"]: case["data"] for case in make_drawn.normal()}


def read(name):
    drawing, more = drawn_attacks.unread()[name]
    return read_agreement(build([show(["First page."]), drawing], **more))


@pytest.mark.parametrize("name", ["bad-note", "bad-form-field"])
def test_a_note_and_a_form_field_are_read(name):
    found = read(name)
    assert BAD in found["texts"][2]
    assert found["unread"] == []


@pytest.mark.parametrize("name", ["bad-picture", "bad-under-other-text"])
def test_words_that_we_cannot_read_are_named_with_their_page(name):
    assert read(name)["unread"] == [2]


@pytest.mark.parametrize("name", NORMAL)
def test_a_logo_or_a_border_is_not_called_unread_words(name):
    assert read_agreement(NORMAL[name])["unread"] == []


def test_no_clause_is_fine_beside_unread_words():
    before = {row["clause"]: row["label"] for row in check_pages(FORM)}
    rows = {row["clause"]: row for row in check_pages(FORM, unread_words=[3])}
    assert "matches" in before.values()
    assert {c for c, row in rows.items() if row["label"] == "matches"} <= {"amenities"}
    assert rows["defects"]["reason"].startswith("Page 3 shows words")


def test_a_missing_clause_stays_missing_and_says_it():
    rows = check_pages({1: "A short letter. " * 9}, unread_words=[1])
    assert {row["label"] for row in rows} == {"missing"}
    assert all("could not read" in row["reason"] for row in rows)
