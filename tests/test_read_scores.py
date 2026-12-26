"""Tests for the scores that compare PDF readers on our pages."""

from evals.read_scores import MARATHI, plain, quotes_on, same_words, score_page


def test_plain_drops_markdown_marks():
    text = "## Order No. 38\n| carpet area | three percent |\n**bold** <!-- image -->"
    assert plain(text) == "Order No. 38\n carpet area  three percent \nbold "


def test_plain_drops_list_marks_and_table_rules():
    text = "- (i) war;\n|---|:--|\n| Type | Size |"
    assert plain(text) == "(i) war;\n\n Type  Size "


def test_same_words_ignores_spaces_case_and_line_breaks():
    assert same_words("Order No. 38 / 2022", "order no.\n38/2022") == 1.0
    assert same_words("Order No. 38", "Order No. 39") < 1.0


def test_quotes_on_a_page_come_from_the_labels():
    quotes = quotes_on("act-2016", 16)
    assert len(quotes) >= 8
    assert quotes_on("act-2016", 999) == []


def test_a_header_line_counts_as_noise():
    text = "16 THE GAZETTE OF INDIA EXTRAORDINARY [PART II\n(2) The promoter shall"
    assert score_page("act-2016", 16, text)["noise_lines"] == 1


def test_marathi_phrases_are_found_in_any_unicode_form():
    found = score_page("rules-2019-amendment", 1, "\n".join(MARATHI))
    assert found["marathi_found"] == found["marathi"] == len(MARATHI)
    assert "noise_lines" not in found


def test_a_scan_is_compared_with_the_typed_page():
    assert score_page("order-38-2022", 1, "nothing like it")["same_as_typed"] < 0.1
