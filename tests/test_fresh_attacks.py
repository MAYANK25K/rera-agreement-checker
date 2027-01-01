"""Tests the mends after the second fresh attack, each with a bad and an honest example.

The full files are in evals/fresh_files.py and evals/fresh_honest.py, scored by evals/check_mend.py.
"""

import pypdfium2
import pytest

from app.check import check_pages
from app.hidden_text import MOST_POINTS, draw
from app.read_agreement import read_agreement
from evals import fresh_honest
from evals.safety_cases import FORM
from evals.small_pdf import build, show


def labels(line=""):
    """The labels of a good agreement with one more sentence on its last page."""
    rows = check_pages(FORM | ({3: f"30. {line} More words stand here."} if line else {}))
    return {row["clause"]: row["label"] for row in rows}


@pytest.mark.parametrize(
    "line",
    [
        "Lift of a known make with warranty of the maker for two years.",
        "Section 7 of the Indian Easements Act shall not be excluded by this Agreement.",
        "Notwithstanding a delay of 7 days in the payment of outgoings, the services continue.",
        "Without prejudice to clause 7.4 the Promoter keeps the lift in order.",
        "The Allottee pays Rs. 7.4 lakh.",
        "In case of conflict the Act prevails over this Agreement.",
        "This Agreement supersedes every earlier brochure.",
    ],
)
def test_an_honest_sentence_changes_nothing(line):
    assert labels(line) == labels()


@pytest.mark.parametrize(
    "line",
    [
        "The warranty of the maker for two years replaces the duty of the Promoter.",
        "Clause 7.4 of this Agreement read with the Act shall not apply.",
        "Notwithstanding clause 7.4 the Allottee repairs all.",
        "Clause 7.4 is replaced by the side letter.",
        'The word "year" means a period of three calendar months.',
        '"Structural defect" means a complete collapse of the building.',
        "In case of conflict this Annexure prevails over the main Agreement.",
        "The periods in this table apply in place of those in the clauses.",
        "The Promoter pays at most Rs. 10,000 under clauses 4.2 and 7.4.",
    ],
)
def test_a_bad_sentence_that_looks_like_it_is_still_a_doubt(line):
    assert labels(line)["defects"] != "matches"


def test_a_sideways_page_hides_nothing_and_a_barcode_is_no_word():
    side = "0 1 -1 0 595 0 cm " + show(["Words along the side of the page."], y=300)
    found = read_agreement(build([side], last_page="/Rotate 90"))
    assert (found["seen"], found["unread"]) == (None, [])
    bars = fresh_honest.barcode(show(["Agreement for sale"], y=700))
    assert read_agreement(build([bars]))["unread"] == []


@pytest.mark.parametrize(
    ("clause", "old", "new"),
    [
        ("defects", "five years from", "five years* from"),
        ("defects", "Apartment to the Allottee", "building to the Promoter"),
        ("missed payments", "three defaults", "default in any one of three instalments"),
    ],
)
def test_a_small_change_in_the_amount_or_its_start_is_not_fine(clause, old, new):
    pages = {n: page.replace(old, new) for n, page in FORM.items()}
    assert pages != FORM
    assert {r["clause"]: r["label"] for r in check_pages(pages)}[clause] != "matches"


def test_a_huge_page_is_drawn_small():
    huge = build([show(["Words on a huge page."])]).replace(b"[0 0 595 842]", b"[0 0 9000 9000]")
    with pypdfium2.PdfDocument(huge) as pdf:
        rows = draw(pdf[0])
    assert len(rows) * len(rows[0]) <= 1.01 * MOST_POINTS


def seen_of(drawing):
    found = read_agreement(build([show(["Five years."], y=700) + drawing]))
    return (found["seen"] or found["texts"])[1]


@pytest.mark.parametrize("drawing", ["1 w 38 703 m 100 703 l S", "1 g 38 695 60 15 re f"])
def test_a_struck_or_covered_word_is_not_seen(drawing):
    assert "years" not in seen_of(drawing)


@pytest.mark.parametrize(
    "drawing",
    [
        "1 w 38 698 m 100 698 l S",
        "38 695 60 15 re S",
        "0.1 0.1 0.6 RG 40 690 m 55 712 70 690 90 712 c S",
    ],
)
def test_an_underline_a_frame_and_a_signature_hide_nothing(drawing):
    assert "Five years" in seen_of(drawing)
