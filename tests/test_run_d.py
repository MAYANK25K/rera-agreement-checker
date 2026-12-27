"""Tests for the choice of pieces that go to the model in evals/run_d.py (no model, no database)."""

import pytest

from evals.run_d import choose, parse_how


def pieces(*tokens):
    return [{"id": n, "text": "x" * t, "tokens": t} for n, t in enumerate(tokens)]


def test_k_pieces_takes_the_first_k_in_the_order_given():
    ranked = pieces(100, 200, 300, 400)
    assert [p["id"] for p in choose(ranked, "k", 3)] == [0, 1, 2]
    assert len(choose(ranked, "k", 10)) == 4


def test_a_budget_fills_with_pieces_and_cuts_the_last_one_to_fit():
    # 100 + 200 = 300 used, 150 tokens left: the third piece (300 tokens) is cut to half.
    sent = choose(pieces(100, 200, 300), "budget", 450)
    assert [p["tokens"] for p in sent] == [100, 200, 150]
    assert len(sent[2]["text"]) == 150


def test_how_is_read_from_one_word():
    assert parse_how("k3") == ("k", 3, False)
    assert parse_how("budget1500") == ("budget", 1500, False)
    with pytest.raises(ValueError):
        parse_how("top3")


def test_an_r_at_the_end_puts_the_best_piece_last():
    assert parse_how("k5r") == ("k", 5, True)
    ranked = pieces(100, 200, 300, 400)
    assert [p["id"] for p in choose(ranked, "k", 3, reverse=True)] == [2, 1, 0]
    # The same pieces are chosen, only the order changes: a reversed list is still the first three.
    assert sorted(p["id"] for p in choose(ranked, "k", 3, reverse=True)) == [0, 1, 2]
