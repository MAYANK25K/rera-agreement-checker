"""Tests the label check: a quote must really be on the page that the label names.

pytest runs it. A model drafts the labels, so an invented quote must never pass.
The last tests run the check on the label files that are in the repo.
"""

from pathlib import Path

import pytest

from evals import check_labels

PAGES = {
    4: "The Promoter shall repair defects within a period of\nfive years from possession.",
    5: "The area is more particularly describedin the “Second Schedule” – annexed.",
}
REPO = Path(__file__).parent.parent


def test_real_quote_passes_over_a_line_break():
    assert check_labels.quote_problem(PAGES, "4", "within a period of five years") == ""


def test_glued_words_and_curly_quotes_do_not_matter():
    quote = 'more particularly described in the "Second Schedule" - annexed'
    assert check_labels.quote_problem(PAGES, "5", quote) == ""


@pytest.mark.parametrize(
    ("page", "quote", "reason"),
    [
        ("4", "within a period of two years from possession", "not in the document"),
        ("5", "within a period of five years", "is on page 4"),
        ("9", "within a period of two years from possession", "page 9 has no checked text"),
        ("4", "five years", "too short"),
        ("4", "", "too short"),
    ],
)
def test_bad_quote_is_explained(page, quote, reason):
    assert reason in check_labels.quote_problem(PAGES, page, quote)


COLUMNS = "id,group,question,facts,doc,page,clause,quote,doc_2,page_2,clause_2,quote_2,sure,why"


def question(**changes):
    row = dict.fromkeys(COLUMNS.split(","), "")
    row |= {"id": "q001", "group": "exact number", "question": "How long?", "facts": "five years"}
    return row | {"sure": "yes", "doc": "act-2016", "page": "15"} | changes


def test_question_without_a_source_fails():
    assert check_labels.question_problems(question(doc="", page=""))


def test_question_outside_the_documents_needs_no_quote():
    row = question(group="not in the documents", facts="not found", doc="", page="")
    assert check_labels.question_problems(row) == []


def test_comma_without_quotes_is_reported(tmp_path):
    file = tmp_path / "questions.csv"
    # "late, no reply" has a comma, so every later column moves one place.
    file.write_text(f"{COLUMNS}\nq-001,trick,late, no reply,facts,,,,,,,,,yes,\n", encoding="utf-8")
    assert "comma" in check_labels.check_file(file)[0]


def test_sources_that_disagree_need_both_quotes():
    quote = "within a period of five years by the allottee from the date of handing over possession"
    row = question(group="sources disagree", quote=quote)
    assert check_labels.question_problems(row) == ["the quote is too short to prove anything"]


def test_second_quote_of_an_agreement_is_checked_too(monkeypatch):
    monkeypatch.setattr(check_labels, "agreement_pages", lambda folder, name: PAGES)
    row = {
        "agreement": "x",
        "label": "differs",
        "page": "4",
        "quote": "within a period of five years",
    }
    assert check_labels.agreement_problems(row, REPO) == []
    row |= {"page_2": "5", "quote_2": "within a period of nine years"}
    assert check_labels.agreement_problems(row, REPO) == ["the quote is not in the document"]


def test_replaced_text_cannot_be_the_main_source():
    old = "A real estate project which has land area less than 500 sq mts but contains more than 8"
    row = question(doc="faq-website", page="1", quote=old)
    assert "replaced" in check_labels.question_problems(row)[0]
    # As the second source it is fine: that is where an old text belongs.
    row = question(group="old against new", quote="within a period of five years by the allottee")
    row |= {"doc_2": "faq-website", "page_2": "1", "quote_2": old}
    assert check_labels.question_problems(row) == []


def test_unknown_group_fails():
    assert "unknown group" in check_labels.question_problems(question(group="numbers"))[0]


@pytest.mark.parametrize(
    "name", ["data/protected.csv", "data/replaced.csv", "evals/agreements/made.csv"]
)
def test_label_files_in_the_repo_are_clean(name):
    assert check_labels.check_file(REPO / name) == []
