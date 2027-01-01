"""Tests for the links that the law texts name: which words count, and where a link leads.

pytest runs it. The sentences are short copies of real ones from the documents.
"""

import pytest

from evals.links import links_of, make_links, paper_names, sections_of, targets

PAPERS = paper_names(["order-38-2022", "order-57-2024", "circular-36-2021", "act-2016"])


def piece(text, doc="faq-website", clause="", number=1, page=1):
    return {"id": number, "doc": doc, "clause": clause, "page": page, "text": text}


def found(text, **more):
    return [(x["to_doc"], x["to_section"]) for x in links_of(piece(text, **more), PAPERS)]


@pytest.mark.parametrize(
    ("text", "to"),
    [
        ("read with MahaRERA Order No. 38 / 2022 dated 13/12/2022", [("order-38-2022", "")]),
        ("in Circular bearing No. 36/2021, it was said", [("circular-36-2021", "")]),
        ("as per section 14(3) of the Act", [("act-2016", "14(3)")]),
        ("under sub-section (2) of\nsection 4", [("act-2016", "4(2)")]),
        ("sub-rule (2) of rule 9", [("rules-2017", "9(2)")]),
        ("Rule 18 of the Maharashtra Real Estate (Regulation) Rules", [("rules-2017", "18")]),
        ("Section 13 and again section 13", [("act-2016", "13")]),
        ("section 17 of the said Act", [("act-2016", "17")]),
    ],
)
def test_words_that_name_a_target(text, to):
    assert found(text) == to


@pytest.mark.parametrize(
    "text",
    [
        "Order No. 99/2022 is not in our documents",
        "paid on 38/2022 without the word before it",
        "section 5 of the Companies Act, 2013",
        "section 195 of the Code of Criminal Procedure, 1973",
        "sub-section (1) without a section",
        "sub-section (1) of section 6 of that Act",
    ],
)
def test_words_that_are_no_link(text):
    assert found(text) == []


def test_a_piece_does_not_link_to_itself():
    assert found("Order No. 38/2022", doc="order-38-2022") == []
    assert found("section 14(3)", doc="act-2016", clause="14(3)") == []


def test_a_link_leads_to_the_part_or_to_the_whole_section():
    law = [
        piece("14. (1) Plans.", "act-2016", "14(1)", 1),
        piece("(3) Defects.", "act-2016", "14(3)", 2),
        piece("15. Transfer.", "act-2016", "15", 3),
        piece("Section 14(3) and section 14 and Order 38/2022", number=4),
        piece("The order.", "order-38-2022", number=5),
    ]
    # Numbers go up by at most two, so the test law starts just before 14.
    law.insert(0, piece("\n".join(f"{n}. X" for n in range(1, 14)), "act-2016", "1", 0))
    led = [targets(link, law, sections_of(law)) for link in make_links(law)]
    assert led == [[5], [2], [1, 2]]


def test_the_numbers_of_a_form_are_no_rules():
    law = [
        piece("1. Short title", "rules-2017", "1", 1, 90),
        piece("2. I say", "rules-2017", "2", 2, 113),
    ]
    assert list(sections_of(law)) == [("rules-2017", "1")]


def test_a_part_that_runs_over_two_pieces_is_reached_whole():
    # Section 4(2)(l)(C) stands in the second piece of 4(2), which has no clause name of its own.
    law = [
        piece("4. (1) Apply.", "act-2016", "4(1)", 1),
        piece("(2) Papers: (a) a copy;", "act-2016", "4(2)", 2),
        piece("(l) a declaration (C) the time", "act-2016", "", 3),
        piece("(3) Online.", "act-2016", "4(3)", 4),
        piece("sub-section (2) of section 4", number=5),
    ]
    law.insert(0, piece("1. A\n2. B\n3. C", "act-2016", "1", 0))
    assert targets(make_links(law)[0], law, sections_of(law)) == [2, 3]
