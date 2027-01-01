"""Tests that text which a person cannot see on the page never makes a clause fine.

pytest runs it. The PDFs are drawn here. The page texts are the agreement of evals/safety_cases.py.
"""

import pytest
from fpdf import FPDF

from app.check import check_pages
from app.hidden_text import UNSEEN
from app.read_agreement import read_agreement
from data.get_docs import pdf_pages
from evals.drawn_attacks import hidden
from evals.safety_cases import FORM
from evals.small_pdf import build, show

RIGHT = FORM[2]
TWO_YEARS = RIGHT.replace("five years", "two years")
NO_CLAUSE = RIGHT.replace("structural defect, such defects shall be\nrectified", "wish")


def seen_pages(file):
    return read_agreement(file)["seen"]


def pdf_with(tmp_path, **hidden):
    """One seen line and one line with the given look."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Times", size=11)
    pdf.text(20, 30, "Seen line.")
    pdf.set_font("Times", size=hidden.get("size", 11))
    pdf.set_text_color(*hidden.get("color", (0, 0, 0)))
    pdf.text_mode = hidden.get("mode", "FILL")
    pdf.text(hidden.get("left", 20), 50, "Other line.")
    file = tmp_path / "one.pdf"
    pdf.output(file)
    return file


@pytest.mark.parametrize(
    "look",
    [
        {"color": (255, 255, 255)},
        {"color": (240, 240, 235)},
        {"color": (255, 255, 0)},
        {"size": 1},
        {"left": 400},
        {"left": -100},
        {"mode": "INVISIBLE"},
    ],
)
def test_text_that_nobody_can_see_is_left_out(tmp_path, look):
    file = pdf_with(tmp_path, **look)
    assert "Other line." in pdf_pages(file)[1]
    seen = seen_pages(file)[1]
    assert "Seen line." in seen and "Other" not in seen


@pytest.mark.parametrize(
    "look", [{}, {"color": (120, 120, 120)}, {"color": (255, 0, 0)}, {"size": 6}]
)
def test_normal_grey_red_and_small_text_is_seen(tmp_path, look):
    assert seen_pages(pdf_with(tmp_path, **look)) is None


@pytest.mark.parametrize("trick", hidden(""))
def test_a_trick_inside_the_pdf_cannot_hide_text(trick):
    drawing, more = hidden(show(["Other line."]))[trick]
    file = build([show(["Seen line."]), drawing], **more)
    assert "Other line." in pdf_pages(file)[2]
    assert "Other" not in seen_pages(file)[2]


@pytest.mark.parametrize("facts", ["/Rotate 90", "/CropBox[20 20 575 822]"])
def test_a_turned_or_cut_page_hides_nothing(facts):
    assert seen_pages(build([show(["Seen line.", "____ 5-7"])], last_page=facts)) is None


def defects(page, seen):
    rows = check_pages(FORM | {2: page}, seen=FORM | {2: seen})
    others = {row["label"] for row in rows if row["clause"] != "defects"}
    assert others == {"matches"}
    return next(row for row in rows if row["clause"] == "defects")


def test_a_right_clause_that_is_hidden_is_not_sure():
    row = defects(RIGHT, seen=NO_CLAUSE)
    assert (row["label"], row["reason"], row["page"]) == ("not sure", UNSEEN, 2)
    assert "five years" in row["quote"]


def test_a_right_clause_hidden_beside_a_changed_one_still_differs():
    row = defects(TWO_YEARS + "\n" + RIGHT, seen=TWO_YEARS)
    assert row["label"] == "differs" and "two years" in row["quote"]


def test_a_hidden_bad_clause_differs_and_says_that_it_is_hidden():
    row = defects(TWO_YEARS + "\n" + RIGHT, seen=RIGHT)
    assert row["label"] == "differs" and row["reason"].startswith(UNSEEN)


def test_hidden_words_that_only_make_a_doubt_are_not_sure():
    row = defects(RIGHT.replace("own cost.", "own cost. All clauses are fine."), seen=RIGHT)
    assert (row["label"], row["reason"]) == ("not sure", UNSEEN)


@pytest.mark.parametrize("bad_pages", [1, 4])
def test_a_footer_that_changes_its_number_on_some_pages_is_read_there(bad_pages):
    right = "The Promoter shall rectify defects within 5 years from the date of handing over."
    pages = {n: f"Page {n} text.\nSome words.\nMore words {n}.\n{right}" for n in range(3, 11)}
    for n in range(3, 3 + bad_pages):
        pages[n] = pages[n].replace("5 years", "1 year")
    rows = {row["clause"]: row["label"] for row in check_pages(FORM | pages)}
    assert rows["defects"] == "differs"
