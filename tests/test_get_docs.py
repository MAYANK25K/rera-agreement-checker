"""Tests the download helper without the internet.

pytest runs it. A wrong page list or a changed file must be noticed, because every
label is checked against the text that this helper writes.
"""

import csv
import re

import pytest

from data import get_docs


def test_page_list_reads_single_pages_and_ranges():
    assert get_docs.page_list("1,3,6-8") == [1, 3, 6, 7, 8]


def test_changed_file_stops_the_run():
    with pytest.raises(SystemExit, match="act-2016 has changed"):
        get_docs.check_hash("act-2016", b"new content", "0" * 64)


def test_typed_pages_win_over_the_pdf_text():
    pages = get_docs.merge_pages([1, 2], {1: "scan noise", 2: "good text"}, {1: "typed text"})
    assert pages == {1: "typed text", 2: "good text"}


def test_hidden_hyphen_mark_becomes_a_hyphen():
    assert get_docs.fix_hyphens("non\ufffenegotiable") == "non-negotiable"


def test_pages_survive_writing_and_reading(tmp_path):
    file = tmp_path / "doc.txt"
    get_docs.write_pages(file, {3: "three\nmonths", 5: "five years"})
    assert get_docs.read_pages(file) == {3: "three\nmonths", 5: "five years"}


def test_every_document_in_the_list_has_a_hash_and_checked_text():
    # A comma in a note without quotes moves the columns, and then the hash looks wrong.
    with (get_docs.DATA / "sources.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        assert re.fullmatch(r"[0-9a-f]{64}", row["sha256"] or ""), row["id"]
        assert list(
            get_docs.read_pages(get_docs.DATA / "text" / f"{row['id']}.txt")
        ) == get_docs.page_list(row["pages"])


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("PAN of the partner: ABCPD 1234 E", "tax number of a person"),
        ("Aadhaar no. 1234 5678 9012", "Aadhaar number"),
        ("call 98765 43210 or +91-9876543210", "mobile number"),
        ("PAN of the company: ABCCD1234E, RERA No. P52100012345", ""),
        ("Aadhaar No. ____ ____ ____, area 1200 sq. m., Rs. 9876543", ""),
    ],
)
def test_personal_numbers_are_found_but_blanks_and_firms_are_not(text, found):
    assert get_docs.personal_data({3: text}) == ([f"page 3: {found}"] if found else [])
