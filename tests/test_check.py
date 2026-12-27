"""Tests the check of an agreement against the eight protected clauses.

pytest runs it. The agreement below uses the wording of the law, so all clauses match. Each test
changes one sentence. The worst mistake is "matches" for a changed clause.
"""

import pytest

from app import check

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
