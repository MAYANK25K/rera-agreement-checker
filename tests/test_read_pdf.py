"""Tests for cleaning page text, for the "please check" mark, and for reading a real scan."""

import pytest

from app.read_pdf import clean, is_broken_font, please_check, read_pdf
from data.get_docs import DATA, read_pages
from evals.read_scores import all_quotes, flat

WORDS = "abcdefghij"


def gazette(n):
    """A page with a header that differs only in its number, and a body unlike other pages."""
    body = "\n".join(f"Rule text {WORDS[n]} line {WORDS[k]}." for k in range(5))
    return f"{n} THE GAZETTE OF INDIA EXTRAORDINARY [PART II\n{body}"


def test_a_header_that_repeats_on_many_pages_goes():
    pages = {n: gazette(n) for n in range(1, 10)}
    cleaned = clean(pages)
    assert "GAZETTE" not in cleaned[4]
    assert cleaned[4] == gazette(4).split("\n", 1)[1]


def test_a_repeated_line_in_the_middle_of_a_page_stays():
    pages = {n: gazette(n).replace("line c.", "allottees.") for n in range(1, 10)}
    assert "allottees." in clean(pages)[5]


def test_short_documents_keep_every_line():
    pages = {1: gazette(1), 2: gazette(2)}
    assert clean(pages) == pages


def test_a_line_in_a_broken_marathi_font_goes():
    assert is_broken_font("¨É½þÉ®úÉ¹]Åõ ¶ÉÉºÉxÉ ®úÉVÉ{ÉjÉ +ºÉÉvÉÉ®úhÉ 109")
    assert not is_broken_font("The promoter shall refund the money within forty-five days.")
    assert clean({1: "¨É½þÉ®úÉ¹]Åõ ¶ÉÉºÉxÉ 109\nRule 18 text."}) == {1: "Rule 18 text."}


def test_an_english_line_with_many_odd_letters_stays():
    # Somebody can hide a bad clause this way. Real lines in a broken font have no English words.
    line = "24A. No claim for defects ÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉÉ is allowed after one year."
    assert clean({1: line}) == {1: line}


def test_cleaning_keeps_every_label_quote():
    lost = []
    for doc, page, quote in all_quotes():
        file = DATA / "text" / f"{doc}.txt"
        if file.exists() and flat(quote) not in flat(clean(read_pages(file))[int(page)]):
            lost.append((doc, page))
    assert lost == []


def test_docling_reads_a_scan_and_trusts_it():
    # Only where the read group and the downloaded PDF exist; the GitHub check has neither.
    pytest.importorskip("docling")
    scan = DATA / "docs" / "order-66-2026.pdf"
    if not scan.exists():
        pytest.skip("run uv run python -m data.get_docs first")
    page = read_pdf(scan)[1]
    assert "Order No.66/2026" in page["text"]
    assert not page["please_check"]


def test_please_check_when_the_reader_is_not_sure():
    assert please_check("fair")
    assert please_check("poor")
    assert not please_check("good")
    assert not please_check("excellent")
