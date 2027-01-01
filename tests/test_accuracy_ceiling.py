"""Tests for the order with the right pieces first, on made-up pieces.

pytest runs it. No model and no database are needed.
"""

from evals import accuracy_ceiling as ac
from evals import accuracy_rerank
from evals.compare_rerank import read_json, write_json

ONE = "the promoter shall refund the money within thirty days"
TWO = "the agent shall keep his accounts for five years in his office"
TEXTS = {n: "x" for n in range(1, 11)} | {11: ONE, 12: TWO}
PIECES = [{"id": n, "doc": "act-2016", "page": 1, "text": t} for n, t in TEXTS.items()]
TODAY = [*range(1, 11), 11]


def row(quote, quote_2=""):
    one = {"id": "q-001", "doc": "act-2016" if quote else "", "page": "1", "quote": quote}
    return one | {"doc_2": "act-2016" if quote_2 else "", "page_2": "1", "quote_2": quote_2}


def test_the_pieces_with_the_quotes_come_first_and_only_once():
    # Piece 12 was not in today's list at all.
    assert ac.right_first(row(ONE, TWO), TODAY, PIECES) == [11, 12, *range(1, 11)]


def test_a_quote_that_runs_over_a_cut_brings_every_piece_with_a_part():
    halves = [p | {"text": t} for p, t in zip(PIECES, (ONE, TWO), strict=False)]
    assert ac.right_first(row(f"{ONE} {TWO}"), [3, 2, 1], halves) == [1, 2, 3]


def test_without_a_label_or_a_piece_that_holds_it_today_stays():
    assert ac.right_first(row(""), TODAY, PIECES) == TODAY
    assert ac.right_first(row("words that stand in none of the pieces"), TODAY, PIECES) == TODAY


def test_the_file_has_the_order_and_the_count(tmp_path, monkeypatch):
    monkeypatch.setattr(ac, "RESULTS", tmp_path)
    monkeypatch.setattr(accuracy_rerank, "RESULTS", tmp_path)
    monkeypatch.setattr(ac, "searched_pieces", lambda _: PIECES)
    monkeypatch.setattr(ac, "read_rows", lambda _: [row(ONE), row("") | {"id": "q-002"}])
    rows = [{"id": "q-001", "order": TODAY}, {"id": "q-002", "order": TODAY}]
    write_json(tmp_path / "today.json", {"rows": rows})
    ac.main("pieces", "today.json")
    saved = read_json(tmp_path / "accuracy-order-ceiling.json")
    assert [r["order"][0] for r in saved["rows"]] == [11, 1]
    assert (saved["questions_with_a_label"], saved["whole_label_in_the_first_8"]) == (1, 1)
    assert saved["today_whole_label_in_the_first_8"] == 0
