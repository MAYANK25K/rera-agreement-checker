"""Tests that private details are hidden before a text goes into a log. All data here is invented.

pytest runs it. The last tests show what the code cannot catch, so nobody trusts it too much.
"""

import logging
import sys

import pytest

from app.hide import hide, hide_record


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("Name: Asha Example, Pune", "Asha"),
        ("Name of the Allottee: ASHA EXAMPLE", "EXAMPLE"),
        ("between Mr. Ravi K. Sample and the Promoter", "Ravi K. Sample"),
        ("Smt Asha Example has paid", "Asha Example"),
        ("Shri. RAVI SAMPLE", "RAVI"),
        ("son of Ravi Sample", "Ravi"),
        ("call 9800000001 now", "9800000001"),
        ("call +91 98000 00001 now", "98000"),
        ("call 098000-00001 now", "00001"),
        ("office 022-20000001", "20000001"),
        ("write to asha.example+flat@mail.example.com today", "asha.example"),
        ("PAN AAAPA0000A", "AAAPA0000A"),
        ("PAN aaapa 0000 a", "0000"),
        ("Aadhaar 0000 1111 2222", "1111"),
        ("voter card ABC0000001", "0000001"),
        ("passport A0000001", "0000001"),
        ("Aadhaar 000011112222", "000011112222"),
    ],
)
def test_private_details_are_hidden(text, secret):
    assert secret in text
    assert secret not in hide(text)
    assert "hidden" in hide(text)


@pytest.mark.parametrize(
    "text",
    [
        "The Promoter shall repair defects for five years.",
        "check id=1a2b3c4d status=200 bytes=1048576 pages=120 seconds=0.42 labels=matches:8",
        "Rs. 45,00,000 on 12/12/2026 under order 38/2022",
    ],
)
def test_other_text_stays(text):
    assert hide(text) == text


def test_the_log_filter_hides_the_values_too():
    record = logging.LogRecord("x", logging.INFO, "", 0, "failed: %s", ("Mr. Ravi Sample",), None)
    assert "Ravi" not in hide_record(record).getMessage()


def test_an_unexpected_error_is_logged_without_its_message():
    # The web server logs such an error with its message, and the message can hold the text.
    private = "Flat 12, the buyer met Ravi Sample"
    try:
        raise ValueError(private)
    except ValueError:
        record = logging.LogRecord("x", logging.ERROR, "", 0, "Exception", (), sys.exc_info())
    line = logging.Formatter().format(hide_record(record))
    assert "ValueError" in line and "test_hide.py" in line
    assert "Flat 12" not in line and "Ravi" not in line


@pytest.mark.parametrize("text", ["I met Ravi Sample there", "mr ravi sample", "श्री रवि"])
def test_known_gap_names_without_a_label_or_capital_letters_stay(text):
    assert hide(text) == text
