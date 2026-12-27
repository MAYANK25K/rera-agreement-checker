"""Tests the NOTE line that warns the answer model about old, wrong and outranked words.

pytest runs it without a database: the pieces are cut from data/text with the same clause cut
that app/db.py stores, and the notes come from data/replaced.csv as the prompt gets them.
"""

from functools import cache

import pytest

from app import answer
from app.cut import clause_pieces
from app.replaced import load_rows, squeeze, swap_old_words, swaps, with_notes
from data.get_docs import DATA, read_pages
from evals import check_labels

ROWS = load_rows()


@cache
def pieces(doc):
    return with_notes(clause_pieces(doc, read_pages(DATA / "text" / f"{doc}.txt")))


def piece(doc, clause=None, page=None, holds=""):
    """The first piece of a document with this clause, page and words. None means any."""
    for p in pieces(doc):
        right_place = clause in (None, p["clause"]) and page in (None, p["page"])
        if right_place and squeeze(holds) in squeeze(p["text"]):
            return p
    raise LookupError(f"no piece {doc} {clause} {page} {holds}")


def test_one_month_in_order_38_gets_a_note():
    note = piece("order-38-2022", holds="within one month from the date of issue")["note"]
    assert "WRONG TODAY" in note and "three months" in note
    assert "rules-2019-amendment page 6" in note
    # Wrong words were never the rule, so there is no day the change counts from.
    assert " from 20" not in note


def test_faq_registration_answers_get_a_note():
    for p in [piece("faq-website", "4", 1), piece("faq-website", "5", 1)]:
        assert "order-62-2024 page 3" in p["note"]
    assert "order-62-2024 page 3" in piece("faq-website", holds="Q37. Our society land")["note"]
    assert "note" not in piece("faq-website", "3", 1)


FEES = [r for r in ROWS if r["doc"] == "rules-2017" and r["page"] in ("94", "101")]


@pytest.mark.parametrize("row", FEES, ids=lambda row: row["page"])
def test_old_fee_gives_way_to_the_new_fee(row):
    # Rule 3(5) and rule 7(3): the saved answer of q-080 still said fifty thousand.
    fee = piece("rules-2017", holds=row["better_quote"])
    assert squeeze(row["quote"]) not in squeeze(fee["text"])
    assert "[replaced from 2019-06-06" in fee["text"] and "ten thousand" in fee["text"]
    assert "note" not in fee


def test_wrong_words_stay_and_keep_their_note():
    order_38 = piece("order-38-2022", holds="within one month from the date of issue")
    assert "WRONG TODAY" in order_38["note"]


def test_old_words_without_new_words_keep_their_note():
    assert "OLD WORDS" in piece("faq-2019", page=8, holds="obligation on a promoter")["note"]


def test_new_words_are_found_over_line_breaks_and_odd_marks():
    row = {"kind": "replaced", "quote": "the “old” rule", "since": "", "better": "x page 1"}
    row["better_quote"] = "the new rule"
    text = "Before the  “old”\nrule, after."
    swapped = swap_old_words(text, row)
    assert swapped == 'Before [replaced by x page 1: "the new rule"], after.'


def test_valid_rule_beside_an_old_one_stays():
    rule_9_2 = piece("rules-2017", "9(2)")
    valid = "allottees in such plot have paid full consideration to the promoter"
    assert squeeze(valid) in squeeze(rule_9_2["text"])
    assert "[replaced from 2019-06-06" in rule_9_2["text"]


@pytest.mark.parametrize("row", ROWS, ids=lambda row: f"{row['doc']}-{row['page']}")
def test_every_row_marks_a_piece(row):
    # A quote cut over two pieces marks nothing, so such a row must be split in two.
    quote = squeeze(row["quote"])
    if swaps(row):
        new = squeeze(row["better_quote"])
        assert any(new in squeeze(p["text"]) for p in pieces(row["doc"]))
        assert not any(quote in squeeze(p["text"]) for p in pieces(row["doc"]))
    else:
        assert any(quote in squeeze(p.get("note", "")) for p in pieces(row["doc"]))


@pytest.mark.parametrize(
    ("doc", "clause", "page"),
    [
        ("act-2016", "19(10)", None),
        ("act-2016", "29(4)", None),
        ("rules-2017", "7.2", None),
        ("order-60-2024", "7.2", None),
        ("faq-website", "30", 5),
    ],
)
def test_unsettled_pairs_have_no_note(doc, clause, page):
    # Our documents do not say which side wins here, so no note may pick one.
    assert "note" not in piece(doc, clause, page)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: f"{row['doc']}-{row['page']}")
def test_better_quote_is_on_its_page(row):
    assert check_labels.better_problem(row) == ""


def test_better_quote_without_a_page_or_on_another_page_fails():
    row = {"better": "act-2016 section 14", "better_quote": "the promoter shall not make"}
    assert "needs a page" in check_labels.better_problem(row)
    row = {"better": "order-62-2024 page 4", "better_quote": ROWS[0]["better_quote"]}
    assert "on page 3" in check_labels.better_problem(row)


def test_note_stands_between_head_and_text():
    plain = {"doc": "act-2016", "page": 14, "text": "ten per cent"}
    assert answer.numbered(with_notes([plain], ROWS)) == "[1] act-2016, page 14\nten per cent"
    marked = plain | {"note": "NOTE, OLD WORDS: x"}
    assert answer.numbered([marked]) == "[1] act-2016, page 14\nNOTE, OLD WORDS: x\nten per cent"
