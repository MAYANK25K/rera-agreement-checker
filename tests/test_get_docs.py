"""Tests the download helper without the internet.

pytest runs it. A wrong page list or a changed file must be noticed, because every
label is checked against the text that this helper writes.
"""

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
