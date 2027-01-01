"""Tests what the check says when code cannot decide, and what each result contains.

pytest runs it. It uses the cases in evals/safety_cases.py. A clause that code cannot judge
must be "not sure", because a wrong "matches" is the worst mistake.
"""

import json

import pytest
from test_check import labels

from app import check
from data.get_docs import DATA, read_pages
from evals.safety_cases import FORM, NEW_WORDS, UNCLEAR


# Code cannot judge these, so it must not say that they are fine.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    UNCLEAR,
)
def test_unclear_change_is_not_sure(clause, old, new):
    assert labels(old, new) == labels() | {clause: "not sure"}


# These passed as "matches" when we only looked for a list of suspicious words.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    NEW_WORDS,
)
def test_words_that_the_law_does_not_use_are_not_sure(clause, old, new):
    assert labels(old, new) == labels() | {clause: "not sure"}


def test_clause_that_is_not_there_is_missing():
    rows = check.check_pages({1: "A short letter. " * 9})
    assert {row["label"] for row in rows} == {"missing"}


def test_nothing_is_missing_when_a_page_has_no_text():
    pages = {1: "A short letter. " * 9, 2: ""}
    assert {row["label"] for row in check.check_pages(pages)} == {"not sure"}


def test_a_file_without_any_text_is_not_checked():
    # The first page has only a stamp, as many scans have.
    with pytest.raises(check.NoText):
        check.check_pages({1: "MahaRERA", 2: ""})


def test_one_is_not_written_as_many():
    old, new = "period of five years", "period of one year"
    form = {n: page.replace(old, new) for n, page in FORM.items()}
    row = next(r for r in check.check_pages(form) if r["clause"] == "defects")
    assert row["reason"] == "It says 1 year, the rule 5 years."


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


def test_only_not_sure_goes_to_the_model(monkeypatch):
    asked = []
    monkeypatch.setattr(check.llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(
        check.read_clause, "decide", lambda found, clause, *_: asked.append(clause) or found
    )
    form = {n: page.replace("five years", "five (2) years") for n, page in FORM.items()}
    assert check.check_pages(form, use_model=True) == check.check_pages(form)
    assert asked == ["defects"]


def test_a_match_says_that_a_page_was_not_read():
    """Review A11: a page that is only a picture can be an addendum that changes a clause."""
    rows = check.check_pages(FORM | {3: ""})
    assert all("page 3" in row["reason"] for row in rows if row["label"] == "matches")


def test_a_broken_letter_in_the_pdf_text_can_still_be_sent():
    """Review B5: a lone half of a letter pair (U+D835) made the answer fail with a bare error."""
    pages = {1: FORM[1].replace("Basement", "Basement\ud835"), 2: FORM[2]}
    json.dumps(check.check_pages(pages), ensure_ascii=False).encode("utf-8")
