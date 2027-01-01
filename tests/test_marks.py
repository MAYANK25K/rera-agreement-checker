"""Tests what the online page marks on the visitor's own pages, on our three example agreements.

pytest runs it. A mark in the wrong place would show a buyer the wrong words, so each marked word
is read back from its place on the page.
"""

import json

import pypdfium2
import pytest

from app import in_browser, marks
from app.deciding_words import words
from evals.demo_page import EXAMPLES
from evals.make_agreements import write_pdf


def checked(name):
    data = (EXAMPLES / "made" / f"{name}.pdf").read_bytes()
    found = json.loads(in_browser.check(data, lambda *_: None))
    return found, pypdfium2.PdfDocument(data)


def read_back(pdf, page, lines):
    """The text inside the boxes. They are in hundredths of the page, from the top left."""
    sheet = pdf[page - 1]
    width, height = sheet.get_size()
    text = sheet.get_textpage()
    parts = []
    for left, top, wide, high in lines:
        place = {"left": left * width / 100, "right": (left + wide) * width / 100}
        place |= {"top": (100 - top) * height / 100, "bottom": (100 - top - high) * height / 100}
        parts.append(text.get_text_bounded(**place).strip())
    return " ".join(parts)


@pytest.mark.parametrize(
    ("clause", "wanted"),
    [
        ("defects", "two years"),
        ("carpet area", "five percent"),
        ("missed payments", "any one default"),
        ("force majeure", "shortage of labour or material"),
        ("conveyance", "the completion of the entire development of the layout"),
    ],
)
def test_the_changed_words_are_found_and_marked_at_their_place(clause, wanted):
    found, pdf = checked("example-2-five-changes")
    row = next(row for row in found["clauses"] if row["clause"] == clause)
    mark = found["marks"][clause]
    assert mark["words"] == wanted
    (place,) = mark["places"]
    assert place["page"] == int(row["page"])
    assert read_back(pdf, place["page"], place["word_lines"]) == wanted
    assert wanted.split()[0] in read_back(pdf, place["page"], place["lines"])


def test_every_clause_that_was_found_has_its_sentence_marked():
    for name in ("example-1-fair", "example-2-five-changes", "example-3-missing"):
        found, pdf = checked(name)
        assert len(found["sizes"]) == len(pdf)
        for row in found["clauses"]:
            assert bool(found["marks"][row["clause"]]["places"]) == bool(row["page"]), row["clause"]


def test_a_reason_without_words_names_what_it_can():
    row = {"clause": "carpet area", "reason": "It says the opposite of the rule."}
    quote = "Promoter shall refund the excess money (without any interest) paid by Allottees"
    assert words(row | {"quote": quote}) == "without any interest"
    found, _ = checked("example-3-missing")
    assert found["marks"]["parking"]["lacks"] == ["length", "breadth", "vertical clearance"]
    assert words(row | {"quote": "", "reason": "No sentence with this rule was found."}) == ""


def test_a_clause_that_goes_over_the_end_of_a_page_is_marked_on_both(tmp_path):
    line = "The Promoter shall repair every structural defect that the Allottee reports within"
    write_pdf(
        tmp_path / "a.pdf", "\n" * 44 + f"{line}\n" * 3 + "a period of two years, at his cost."
    )
    pdf = pypdfium2.PdfDocument(tmp_path / "a.pdf")
    assert len(pdf) == 2
    quote = " ".join([line] * 3 + ["a period of two years, at his cost."])
    row = {"clause": "defects", "page": 1, "quote": quote}
    mark = marks.mark_row(pdf, row | {"reason": "It says 2 years, the rule 5 years."})
    first, second = mark["places"]
    assert first["lines"] and not first["word_lines"]
    assert read_back(pdf, 2, second["word_lines"]) == "two years"


def test_a_small_word_that_stands_there_twice_is_not_marked():
    row = {"clause": "defects", "reason": 'The words "not" may change the rule.'}
    assert words(row | {"quote": "It is not so."}) == "not"
    assert words(row | {"quote": "It is not so and not that."}) == ""


def test_a_page_is_drawn_in_colours_that_the_browser_can_show():
    checked("example-1-fair")
    width, height, pixels = in_browser.draw(1, 300)
    assert width == 300 and len(pixels) == width * height * 4
    assert set(pixels[3::4]) == {255} and len(set(pixels[::4])) > 1


def test_a_clause_that_starts_with_the_last_words_of_a_page_is_marked():
    """In made-09 a page ends with the first three words of the sentence."""
    page = "Second Schedule\r\nAbove Referred to"
    quote = "Above Referred to The common areas and facilities, with their size, are listed below."
    start, end, ends_here = marks.find_quote(page, quote)
    assert page[start:end] == "Above Referred to" and not ends_here
    assert marks.find_quote("Above all, a page about other things.", quote) is None
