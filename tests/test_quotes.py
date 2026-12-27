"""Tests for the quote check: what counts as the same sentence, and what does not.

pytest runs it. The clause below has the faults of our real PDF texts: line breaks, curly quotes
and a missing space.
"""

import pytest

from app.quotes import NOT_THERE, TOO_SHORT, quote_problem, source_of

CLAUSE = """14. (3) In case any structural defect is brought to the notice of the
promoter within a period of five years by the allottee from the date of handing over
possession, it shall be the duty of the promoter to rectify such “defects”  without further
charge, within 30 days,and the builder is unable to refuse. The cap is 1.5 per cent of the cost."""


@pytest.mark.parametrize(
    "quote",
    [
        "brought to the notice of the promoter within a period of five years",
        'the duty of the promoter to rectify such "defects" without further charge',
        "the duty of the promoter to rectify such 'defects' without further charge",
        "It shall be the duty of the promoter to rectify",
        "without further charge, within 30 days, and the builder",
        "it shall be the duty of the promoter to rectify.",
        "within a period of five years ... without further charge",
        "within a period of five years [...] without further charge…",
    ],
)
def test_the_same_words_pass(quote):
    assert quote_problem(quote, CLAUSE) == ""


@pytest.mark.parametrize(
    "quote",
    [
        "brought to the notice of the promoter within a period of two years",
        "it shall be the right of the promoter to rectify such defects",
        "the promoter to rectify such defects with further charge",
        # Real words in the wrong order would build a new rule.
        "without further charge ... within a period of five years",
        "within a period of five years ... he pays double the price",
    ],
)
def test_changed_words_or_numbers_fail(quote):
    assert quote_problem(quote, CLAUSE) == NOT_THERE


def test_a_quote_may_not_start_or_end_inside_a_word_or_number():
    assert quote_problem("able to refuse. The cap is 1.5 per cent", CLAUSE) == NOT_THERE
    assert quote_problem(
        "5 per cent of the total cost", "At most 1.5 per cent of the total cost"
    ) == (NOT_THERE)
    assert quote_problem("the builder is unable to refuse. The cap is 1", CLAUSE) == NOT_THERE


def test_a_quote_too_short_to_prove_anything_fails():
    assert quote_problem("within 30 days", CLAUSE) == TOO_SHORT
    assert quote_problem("", CLAUSE) == TOO_SHORT
    # A tiny part between dots could come from anywhere in the clause.
    assert quote_problem("within a period of five years ... charge", CLAUSE) == TOO_SHORT


def test_blanks_of_a_model_form_do_not_count_as_a_shortened_quote():
    form = "ii. Amount of Rs......./-(..........) (not exceeding 45% of the total consideration)"
    assert quote_problem(form, f"{form} to be paid to the Promoter") == ""


def test_the_source_is_the_clause_or_the_better_words_of_its_note():
    clause = {
        "doc": "rules-2017",
        "page": 94,
        "last_page": 95,
        "text": "a minimum of fifty thousand",
    }
    row = {"doc": "rules-2017", "quote": "minimum of fifty", "better": "rules-2019 page 3"}
    row |= {"kind": "replaced", "since": "2019-06-06"}
    row["better_quote"] = "a minimum of rupees ten thousand only"
    assert source_of("a minimum of fifty thousand", clause, [row]) == "rules-2017, page 94 to 95"
    # The model reads the better words in the NOTE above the clause, so it may quote them.
    assert source_of("a minimum of rupees ten thousand", clause, [row]) == "rules-2019 page 3"
    other = [row | {"doc": "act-2016"}]
    assert source_of("a minimum of rupees ten thousand", clause, other) == ""
