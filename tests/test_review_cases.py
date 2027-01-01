"""Changed clauses from the phase 9 review that code called "matches", the worst mistake.

Each case changes one sentence of FORM in evals/safety_cases.py. The numbers name the findings in
the review: A1 a range, A2 an amount of another kind, A3 the start of a refund, A4 the rupee sign,
A9 Marathi words. Code alone may say "differs" or "not sure", never "matches".
"""

import pytest

from evals.review_cases import label, pages_of

IN_PLACE = [
    ("defects", "five years", "two to five years"),  # A1
    ("defects", "five years", "2 to 5 years"),
    ("defects", "five years", "2-5 years"),
    ("missed payments", "three defaults", "two or three defaults"),
    ("missed payments", "fifteen days", "seven to fifteen days"),
    ("missed payments", "three defaults", "three defaults or any default of thirty days"),  # A2
    ("missed payments", "the instalments of sale", "fifty per cent of the instalments of sale"),
    ("missed payments", "the instalments of sale", "50% of the instalments of sale"),
    (
        "carpet area",
        "annual interest at the rate\nspecified in the Rules",
        "annual interest at the rate of 1%",
    ),
    (
        "missed payments",
        "days of the termination",
        "days of handing over possession of the Apartment to any other purchaser",
    ),  # A3
    (
        "missed payments",
        "days of the termination",
        "days of sale of the Apartment to any other Allottee",
    ),
    ("carpet area", "forty-five days", "forty-five days of handing over possession"),
    ("defects", "at his own cost.", "at his own cost. लिफ्ट आणि गळती यांना हे लागू नाही."),  # A9
    ("society", "shall apply", "may apply"),  # A7
    ("society", "The Promoter shall apply", "The Allottee shall apply"),
    ("conveyance", "shall, within", "may, within"),
    (
        "force majeure",
        "extension of time for giving delivery, if",
        "extension of time for shortage of labour or delay in approvals, and if",
    ),  # A6
    (
        "force majeure",
        "any other\ncalamity caused by nature",
        "any other case affecting the regular development of the project",
    ),
    (
        "force majeure",
        "any other\ncalamity caused by nature",
        "any other calamity caused by nature or where another authority affects the project",
    ),
]


@pytest.mark.parametrize(("clause", "old", "new"), IN_PLACE)
def test_a_changed_sentence_is_never_called_fine(clause, old, new):
    assert label(clause, pages_of(old, new)) != "matches"


ADDED = [
    ("society", "The society shall be formed within 3 years after the transfer of the last flat."),
    (
        "missed payments",
        (
            "If the Allottee fails to execute any document or commits one default, "
            "the Promoter may terminate this Agreement at once without notice."
        ),
    ),  # A5
    (
        "force majeure",
        "The Promoter shall not be liable for any delay caused by strikes, pandemic or shortage of labour.",
    ),  # A6
    (
        "force majeure",
        "The date of possession shall stand extended due to strikes, pandemic or shortage of material.",
    ),
    ("amenities", "The Promoter shall not be bound to provide any of the amenities."),  # A8
    ("amenities", "The Promoter may at its sole discretion omit the amenities in the building."),
    (
        "amenities",
        "The date of handover and the size of the amenities shall be decided by the Promoter later.",
    ),
    ("parking", "The Allottee shall pay Rs. 5,00,000 for the open car parking space No. 7."),  # A4
    ("defects", "Clause 7.4 shall not apply to lifts, pumps and waterproofing."),  # A10
    ("conveyance", "The land shall be handed to the society only after 10 years."),
    ("defects", "The Promoter gives no warranty for leakage."),
    (
        "carpet area",
        "The area of the Apartment may be up to 10% smaller and no money is payable for this.",
    ),
    (
        "missed payments",
        "If the Allottee delays any one payment, the booking shall stand forfeited at once.",
    ),
]


@pytest.mark.parametrize(("clause", "text"), ADDED)
def test_an_added_clause_is_never_called_fine(clause, text):
    assert label(clause, pages_of("", "", text)) != "matches"


def test_open_parking_sold_for_rupees_is_not_fine():
    text = "The Promoter agrees to allot to the Allottee an open car parking space No. 7 for ₹5,00,000/-."
    assert label("parking", pages_of("", "", text)) != "matches"  # A4


def test_without_any_default_is_not_a_change():
    """public-04 was once won for this wrong reason."""
    new = "On the allottee, without any default of the Promoter, committing three defaults"
    assert label("missed payments", pages_of("On the allottee committing three defaults", new)) != (
        "differs"
    )


def test_a_range_with_the_right_number_alone_still_matches():
    """The fix for ranges must not catch a single right number."""
    assert label("defects", pages_of("five years", "5 (five) years")) == "matches"
