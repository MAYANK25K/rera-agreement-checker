"""Tests for the reranker on a saved first list, with a fake reranker and made-up files.

pytest runs it. No server and no database are needed.
"""

import pytest

from evals import accuracy_rerank as ar
from evals.compare_rerank import read_json, write_json

QUOTE = "the promoter shall refund the money within thirty days"


@pytest.fixture
def results(tmp_path, monkeypatch):
    """Two saved lists, the pieces, and a reranker that likes the longest text."""
    monkeypatch.setattr(ar, "RESULTS", tmp_path)
    write_json(tmp_path / "one.json", {"rows": [{"id": "q-001", "found": [1, 2, 3]}]})
    write_json(tmp_path / "two.json", {"rows": [{"id": "q-001", "found": [3, 2, 4]}]})
    monkeypatch.setattr(ar, "read_rows", lambda _: [{"id": "q-001", "question": "my own words"}])
    pieces = [{"id": n, "doc": "act-2016", "page": 1, "text": "x" * n} for n in range(1, 5)]
    write_json(tmp_path / "pieces.json", pieces)
    asked = []
    longest = lambda question, texts: asked.append(question) or [len(t) for t in texts]
    monkeypatch.setattr(ar, "server_scorer", lambda url: longest)
    return tmp_path, asked


def test_the_order_of_a_joined_list_is_saved_with_its_source(results):
    folder, _ = results
    ar.run("new", "one.json+two.json", "question", folder / "pieces.json", "url")
    saved = read_json(folder / "accuracy-order-new.json")
    assert saved["rows"][0]["order"] == [4, 3, 2, 1]
    assert (saved["lists"], saved["questions"]) == ("one.json+two.json", "questions.csv")


def test_the_reranker_reads_the_rewrite_and_falls_back_to_the_question(results, monkeypatch):
    folder, asked = results
    saved = {"q-001": {"rewrite": {"question": "words of the law"}}}
    for outputs in (saved, {"q-001": {"rewrite": None}}):
        monkeypatch.setattr(ar, "model_outputs", lambda out=outputs: out)
        ar.run("new", "one.json", "rewrite", folder / "pieces.json", "url")
    assert asked == ["words of the law", "my own words"]


def test_a_question_that_was_never_rewritten_stops_the_run(results, monkeypatch):
    folder, _ = results
    monkeypatch.setattr(ar, "model_outputs", dict)
    with pytest.raises(SystemExit):
        ar.run("new", "one.json", "rewrite", folder / "pieces.json", "url")


def test_a_saved_list_counts_as_an_order_when_no_reranker_follows(results):
    assert ar.order_of("one.json") == {"q-001": [1, 2, 3]}


def test_only_the_first_eight_decide_and_one_win_can_be_luck():
    by_id = {n: {"id": n, "doc": "act-2016", "page": 1, "text": "x"} for n in range(1, 10)}
    by_id[1]["text"] = QUOTE
    row = {"group": "trick", "doc": "act-2016", "page": "1", "quote": QUOTE, "doc_2": ""}
    rows = [row | {"id": n, "page_2": "", "quote_2": ""} for n in range(10)]
    low, high = [*range(2, 10), 1], [1, *range(2, 10)]
    orders = {"today": dict.fromkeys(range(10), low), "all": dict.fromkeys(range(10), high)}
    orders["one"] = orders["today"] | {0: high}
    ways = ar.compare(orders, rows, by_id)["ways"]
    assert ways["today"]["reached"] == {5: 0, 8: 0, 12: 10, 16: 10}
    assert (ways["all"]["net"], ways["all"]["more_than_luck"]) == (10, True)
    assert (ways["one"]["won"], ways["one"]["more_than_luck"]) == ([0], False)
