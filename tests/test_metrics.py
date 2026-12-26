"""Tests the search scores that every later phase is compared with.

pytest runs it. The numbers are worked out by hand in the comments, so a wrong
formula cannot hide behind a result that only looks reasonable.
"""

import pytest

from evals.metrics import bootstrap_gap, fill_budget, is_right, mrr, quotes_reached, recall_at_k


def piece(text, tokens, doc="act-2016", page=16, last_page=16):
    return {"doc": doc, "page": page, "last_page": last_page, "text": text, "tokens": tokens}


def test_fill_budget_takes_pieces_in_order_and_cuts_the_last_one():
    # 40 + 50 tokens fit into 100. The third piece has room for 10 of its 20 tokens: half its letters.
    ranked = [piece("a" * 40, 40), piece("b" * 50, 50), piece("cdefghijkl" * 2, 20)]
    sent = fill_budget(ranked, 100)
    assert [p["text"] for p in sent] == ["a" * 40, "b" * 50, "cdefghijkl"]
    assert sum(p["tokens"] for p in sent) == 100


def test_a_quote_reaches_the_model_only_whole_and_from_its_own_page():
    sources = [("act-2016", "17", "withinthreemonths")]
    assert quotes_reached([piece("deed within three\nmonths", 5, page=16, last_page=17)], sources)
    assert not quotes_reached([piece("deed within three", 5, page=16, last_page=17)], sources)
    assert not quotes_reached([piece("within three months", 5, page=18, last_page=18)], sources)
    two = sources + [("rules-2017", "109", "SBIrate")]
    assert not quotes_reached([piece("within three months", 5, page=17, last_page=17)], two)


def test_a_clause_piece_that_runs_over_a_page_end_is_right_for_a_quote_on_its_second_page():
    text = "x the promoter shall refund the money within forty-five days"
    # Label quotes are stored without spaces (squeeze), as label_sources gives them.
    sources = [("act-2016", "17", text[2:].replace(" ", ""))]
    assert is_right(piece(text, 20, page=16, last_page=17), sources)
    assert not is_right(piece(text, 20, page=16, last_page=16), sources)
    assert not is_right(piece(text, 20, page=18, last_page=19), sources)


def test_recall_counts_only_the_first_k_places():
    # Two right pieces, "b" and "d". Only "b" is in the first three places.
    assert recall_at_k(["a", "b", "c", "d"], {"b", "d"}, 3) == 0.5
    assert recall_at_k(["a", "b", "c", "d"], {"b", "d"}, 4) == 1.0


def test_recall_is_zero_when_nothing_right_is_found():
    assert recall_at_k(["a", "b"], {"z"}, 5) == 0.0


def test_recall_needs_something_to_find():
    # A question outside the documents has no right piece. It must be left out, not scored.
    with pytest.raises(ValueError):
        recall_at_k(["a"], set(), 5)


def test_mrr_takes_the_mean_of_one_over_the_first_right_place():
    # First right piece at place 1, place 2, and never: (1 + 1/2 + 0) / 3 = 0.5
    runs = [(["a", "b"], {"a"}), (["a", "b"], {"b"}), (["a", "b"], {"z"})]
    assert mrr(runs) == pytest.approx(0.5)


def test_mrr_looks_only_at_the_first_right_piece():
    # A second right piece later in the list does not raise the score.
    assert mrr([(["x", "a", "b"], {"a", "b"})]) == 0.5


def test_mrr_of_no_runs_is_an_error():
    with pytest.raises(ValueError):
        mrr([])


def test_gap_has_no_range_when_the_results_never_differ():
    # Every resample picks questions where A and B agree, so every gap is the same.
    assert bootstrap_gap([1, 0, 1], [1, 0, 1]) == (0.0, 0.0)
    assert bootstrap_gap([1, 1, 1], [0, 0, 0]) == (1.0, 1.0)


def test_gap_range_holds_zero_when_each_side_wins_half():
    # A wins 50 questions, B wins the other 50: the true gap is 0, luck moves it both ways.
    low, high = bootstrap_gap([1, 0] * 50, [0, 1] * 50)
    assert low < 0 < high


def test_gap_needs_the_same_questions_on_both_sides():
    with pytest.raises(ValueError):
        bootstrap_gap([1, 0], [1])
