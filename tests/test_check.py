"""Tests the check of an agreement against the eight protected clauses.

pytest runs it. The agreement below uses the wording of the law, so all clauses match. Each test
changes one sentence. The worst mistake is "matches" for a changed clause.
"""

import pytest

from app import check
from data.get_docs import DATA, read_pages

FORM = {
    1: """1(a) The Promoter hereby agrees to sell to the Allottee covered parking spaces bearing No. ____
admeasuring ____ sq. ft. having ____ ft. length x ____ ft. breadth x ____ ft. vertical clearance
and situated at Basement.
1(g) The Promoter shall confirm the area by furnishing details of the changes, if any, in the carpet area, subject to
a variation cap of three percent. If there is any reduction in the carpet area then Promoter shall
refund the excess money paid by Allottee within forty-five days with annual interest at the rate
specified in the Rules.
4.2 On the allottee committing three defaults of payment of instalments, the Promoter shall at his
own option, may terminate this Agreement:
Provided that, Promoter shall give notice of fifteen days in writing to the Allottee, by Registered
Post AD and mail at the e-mail address, of his intention to terminate this Agreement.
Provided further that upon termination the Promoter shall refund to the Allottee within a period of
thirty days of the termination, the instalments of sale consideration of the Apartment.""",
    2: """6. The Promoter shall be entitled to reasonable extension of time for giving delivery, if
the completion is delayed on account of war, flood, drought, fire, cyclone, earthquake or any other
calamity caused by nature.
7.4 If within a period of five years from the date of handing over the Apartment to the Allottee,
the Allottee brings to the notice of the Promoter any structural defect, such defects shall be
rectified by the Promoter at his own cost.
9. The Promoter shall apply for registration of the Society within three months from the date on
which fifty one per cent of the total number of allottees have booked their apartment.
9.1 The Promoter shall, within three months from the date of issue of the occupancy certificate,
cause to be transferred to the society all the right, title and the interest.
10. The Allottee shall use the Apartment as a residence.
Second Schedule Above Referred to
A.) Description of the common areas provided:
Proposed Date of handover for use. Size/area of the common areas
B.) Facilities/ amenities provided within the building:
Proposed Date of handing over to the Society. Size/area of the facilities""",
}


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
    [
        ("five years", "5 (five) years"),
        ("five years", "sixty months"),
        ("three percent", "3%"),
        ("forty-five days", "45 days"),
        ("fifteen days", "fifteen (15) days"),
        ("fifty one per cent", "51%"),
        ("Promoter", "Developer"),
        ("Allottee", "Purchaser"),
        ("at his own cost", "free of cost"),
        ("bearing No. ____\n", "bearing Nos____"),
        ("handing over the Apartment", "handing over possession of the Flat"),
        ("within three months from the date on\nwhich", "not later than 3 months after"),
        ("subject to\na variation cap of", "which shall in no case exceed"),
        ("any other\ncalamity caused by nature", "another natural calamity"),
    ],
)
def test_harmless_words_change_nothing(old, new):
    assert labels(old, new) == labels()


# Safety test 2 of the plan, and the same for every other number.
@pytest.mark.parametrize(
    ("clause", "old", "new"),
    [
        ("defects", "five years", "two years"),
        ("defects", "five years", "2 years"),
        ("carpet area", "three percent", "five percent"),
        ("carpet area", "forty-five days", "ninety days"),
        ("missed payments", "three defaults", "two defaults"),
        ("missed payments", "fifteen days", "seven days"),
        ("missed payments", "thirty days", "6 months"),
        ("society", "Society within three months", "Society within six months"),
        ("society", "fifty one per cent", "seventy five per cent"),
        ("conveyance", "shall, within three months", "shall, within 12 months"),
        ("force majeure", "earthquake", "shortage of labour, earthquake"),
        ("parking", "x ____ ft. vertical clearance", ""),
        ("amenities", "Size/area of the facilities", ""),
        ("amenities", "A.) Description", "The Promoter may withdraw any of them.\nA.) Description"),
        (
            "society",
            "fifty one per cent of the total number of allottees have booked",
            "all are sold",
        ),
        ("conveyance", "issue of the occupancy certificate", "completion of the layout"),
    ],
)
def test_changed_rule_differs(clause, old, new):
    assert labels(old, new) == labels() | {clause: "differs"}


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
