"""Tests what the check says when code cannot decide, and what each result contains.

pytest runs it. It uses the agreement in tests/test_check.py. A clause that code cannot judge
must be "not sure", because a wrong "matches" is the worst mistake.
"""

import pytest
from test_check import FORM, labels

from app import check
from data.get_docs import DATA, read_pages


# Code cannot judge these, so it must not say that they are fine.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    [
        ("defects", "any structural defect", "any structural defect except waterproofing"),
        ("defects", "at his own cost.", "at his own cost. This does not cover lifts."),
        ("defects", "five years", "five (2) years"),
        ("carpet area", "within forty-five days with annual interest", "in due course"),
        ("missed payments", " and mail at the e-mail address", ""),
        ("missed payments", "three defaults", "default"),
        ("conveyance", "issue of the occupancy certificate", "registration of the society"),
        ("conveyance", "certificate,", "certificate or sale of all flats, whichever is later,"),
        ("force majeure", "caused by nature", "caused by nature or any court order"),
        ("force majeure", "or any other", "act of God or any other"),
        ("defects", "within a period of five", "within a period not exceeding five"),
        ("amenities", "A.) Description", "The facilities are indicative.\nA.) Description"),
        ("parking", "at Basement", "at Basement, which the Promoter may relocate"),
    ],
)
def test_unclear_change_is_not_sure(clause, old, new):
    assert labels(old, new) == labels() | {clause: "not sure"}


# These passed as "matches" when we only looked for a list of suspicious words.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    [
        ("defects", "at his own cost.", "at his own cost, limited to Rs. 10,000."),
        ("defects", "structural defect,", "structural defect (leakage is outside this clause),"),
        ("carpet area", "three percent", "three percent on each floor plus two percent"),
        ("missed payments", "days of the termination", "days after resale"),
        ("missed payments", "three defaults", "three defaults or any single default for 15 days"),
        ("society", "which fifty one", "which the Promoter decides that fifty one"),
        ("conveyance", "occupancy certificate,", "occupancy certificate of the whole township,"),
        ("conveyance", "occupancy certificate,", "occupancy certificate and payment of all dues,"),
        ("amenities", "A.) Description", "This list creates no obligation.\nA.) Description"),
        ("parking", "at Basement.", "at Basement. The Promoter can shift it to another place."),
    ],
)
def test_words_that_the_law_does_not_use_are_not_sure(clause, old, new):
    assert labels(old, new) == labels() | {clause: "not sure"}


def test_clause_that_is_not_there_is_missing():
    rows = check.check_pages({1: "A short letter. " * 9})
    assert {row["label"] for row in rows} == {"missing"}


def test_nothing_is_missing_when_a_page_has_no_text():
    pages = {1: "A short letter. " * 9, 2: ""}
    assert {row["label"] for row in check.check_pages(pages)} == {"not sure"}


def test_result_quotes_both_sides_with_the_page():
    row = next(r for r in check.check_pages(FORM) if r["clause"] == "defects")
    assert (row["page"], row["doc"], row["rule_page"]) == (2, "act-2016", 15)
    assert "five years from the date of handing over" in row["quote"]
    assert "five years by the allottee" in row["rule_quote"]
    assert row["reason"]


@pytest.mark.parametrize(
    ("deal", "label"),
    [
        ("without any consideration", "matches"),
        ("for the consideration of Rs. 5,00,000", "differs"),
    ],
)
def test_open_parking_may_not_be_sold(deal, label):
    extra = (
        f"35. The Promoter agrees to allot to the Allottee an open car parking space No. 7 {deal}."
    )
    rows = check.check_pages(FORM | {3: extra})
    assert {r["clause"]: r["label"] for r in rows}["parking"] == label


def test_recital_and_unsigned_agreement_are_not_the_clause():
    # Both sentences are in the official form. They are not about the parking or missed payments.
    extra = """
The Promoter agrees to sell the Apartment and the garage/covered parking (if applicable).
If the Allottee fails to execute this Agreement within 30 days, the Promoter shall serve a notice
for rectifying the default within 15 days, or the application shall be treated as cancelled."""
    rows = check.check_pages(FORM | {3: extra})
    assert {row["label"] for row in rows} == {"matches"}


def test_official_form_is_never_called_fine_where_it_breaks_the_law():
    # docs/decisions.md, phase 1: the form differs from the law in these three clauses.
    form = read_pages(DATA / "text" / "order-60-2024.txt")
    rows = check.check_pages({n: text for n, text in form.items() if n >= 17})
    found = {row["clause"]: row["label"] for row in rows}
    assert found["society"] == "missing"
    assert found["conveyance"] == found["force majeure"] == "not sure"


def test_only_not_sure_goes_to_the_later_step(monkeypatch):
    asked = []
    monkeypatch.setattr(check, "decide_not_sure", lambda row: asked.append(row) or row)
    form = {n: page.replace("five years", "five (2) years") for n, page in FORM.items()}
    check.check_pages(form)
    assert [row["clause"] for row in asked] == ["defects"]
