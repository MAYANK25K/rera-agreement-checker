"""Tests how code reads numbers, periods and percentages from the words of a clause.

pytest runs it. A number that is read wrong can hide a changed clause, so a number that
does not agree with itself must come out as unread and never as a guess.
"""

import pytest

from app.amounts import amounts, compare, plain_numbers


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("within three (3) months from", [(3, "months")]),
        ("Five [05] years", [(5, "years")]),
        ("a cap of three percent.", [(3, "%")]),
        ("Three [3%] Per Cent", [(3, "%")]),
        ("fifty one per cent. of the buyers", [(51, "%")]),
        ("within forty-five days", [(45, "days")]),
        ("notice of a 15-day period", [(15, "days")]),
        ("one hundred and twenty days", [(120, "days")]),
        ("3 (three months", [(3, "months")]),
        ("two consecutive defaults", [(2, "defaults")]),
        ("three\ncalendar months", [(3, "months")]),
        ("1.5 years", [(1.5, "years")]),
    ],
)
def test_reads_digits_and_words(text, found):
    assert amounts(plain_numbers(text)) == found


@pytest.mark.parametrize(
    "text", ["three (2) months", "five two years", "____ months", "30 working days"]
)
def test_unclear_number_is_not_guessed(text):
    assert amounts(plain_numbers(text)) == []


@pytest.mark.parametrize(
    ("value", "unit", "side", "limit", "result"),
    [
        (2, "months", "most", (3, "months"), "right"),
        (4, "months", "most", (3, "months"), "wrong"),
        (60, "months", "least", (5, "years"), "right"),
        (2, "years", "least", (5, "years"), "wrong"),
        (2, "weeks", "least", (15, "days"), "wrong"),
        (6, "months", "most", (45, "days"), "wrong"),
        (90, "days", "most", (3, "months"), "unclear"),
    ],
)
def test_compares_with_the_limit(value, unit, side, limit, result):
    assert compare((value, unit), side, limit) == result
