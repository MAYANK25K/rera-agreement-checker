"""Tests that a broken word is found by the rules, and that good words stay as they are."""

import pytest

from app.check import check_pages
from app.plain_words import plain_words
from evals.safety_cases import FORM


@pytest.mark.parametrize(
    "broken",
    ["d\u00e9fects", "d e f e c t s", "def\u00adects", "def-ects", "de-\nfects", "def ects"]
    + ["def\u0435cts", "de\u200bfects", "\uff44efects"],
)
def test_a_broken_word_is_found(broken):
    assert plain_words(f"No claim for {broken} is allowed.") == "No claim for defects is allowed."
    line = f"24A. No claim for {broken} is allowed after one year."
    rows = {row["clause"]: row["label"] for row in check_pages(FORM | {3: line + " More words."})}
    assert rows["defects"] != "matches"


def test_a_good_word_over_a_line_end_stays_fine():
    pages = {n: page.replace("rectified", "recti-fied") for n, page in FORM.items()}
    assert pages != FORM
    assert [r["label"] for r in check_pages(pages)] == [r["label"] for r in check_pages(FORM)]


@pytest.mark.parametrize(
    "text",
    [
        "it affects the price",
        "within twenty-five days",
        "a self-contained Flat",
        "any one of them",
        "10 m\u00b2 and \u00bd",
    ]
    + ["Flat B - 12, Navi-Mumbai", "महाराष्ट्र शासन", "¨É½þÉ®úÉ¹]Åõ ¶ÉÉºÉxÉ ®úÉVÉ{ÉjÉ"],
)
def test_other_text_stays(text):
    assert plain_words(text) == text


def test_english_words_between_odd_letters_are_read():
    assert plain_words("for defects \u00c9\u00c9\u00c9\u00c9\u00c9\u00c9\u00c9\u00c9") == "defects"
