"""Tests for the training of the embedding model: the wrong examples, the test check, and the memory.

pytest runs it. A small fake model compares common letters, so nothing is downloaded or trained.
"""

from evals import train_embedding as te
from evals.train_embedding import longest_first, with_hard_wrong
from evals.training_memory import lora_numbers


class Scores(list):
    """Just enough of a tensor for with_hard_wrong."""

    def max(self, dim):
        self.values = Scores(max(row) for row in self)
        return self

    def tolist(self):
        return list(self)


class FakeModel:
    def encode(self, texts, **_):
        return [set(text.split()) for text in texts]

    def similarity(self, ones, others):
        return Scores([len(a & b) / len(a | b) for b in others] for a in ones)


PIECES = [
    {"id": 1, "text": "the refund is paid within thirty days"},
    {"id": 2, "text": "again the refund is paid within thirty days"},
    {"id": 3, "text": "the refund is paid within forty days"},
    {"id": 4, "text": "parking"},
]


def row(question):
    return {"question": question, "quote": "is paid within thirty days", "piece": 1}


def test_the_wrong_piece_is_close_but_does_not_hold_the_quote():
    out = with_hard_wrong(
        FakeModel(), [row("the refund is paid within thirty days when")], PIECES, ["fee"]
    )
    assert out[0]["positive"] == PIECES[0]["text"]
    assert out[0]["negative"] == PIECES[2]["text"]


def test_a_copy_of_the_right_clause_is_never_the_wrong_example():
    # The copy has a line break and a capital, so a search letter by letter does not see the quote.
    copy = {"id": 5, "text": "the refund is paid Within\nthirty days when asked"}
    rows = [row("the refund is paid within thirty days when")]
    out = with_hard_wrong(FakeModel(), rows, [*PIECES, copy], ["fee"])
    assert out[0]["negative"] == PIECES[2]["text"]


def test_the_small_trial_takes_the_longest_pieces():
    # The trial measures the memory, so it needs the longest texts and not the first ones.
    rows = [row("a") | {"piece": n} for n in (4, 1, 2)]
    assert [r["piece"] for r in longest_first(rows, PIECES)] == [2, 1, 4]


def test_a_question_close_to_a_test_question_is_dropped():
    question = "the refund is paid within thirty days when"
    assert with_hard_wrong(FakeModel(), [row(question)], PIECES, [question]) == []


def test_lora_numbers_by_hand():
    # One layer at rank 1: 3072 + 2048 + 2048 + 3072 for the attention, 3 x 4096 for the rest.
    assert lora_numbers(1) == 28 * (3072 + 2048 + 2048 + 3072 + 3 * 4096)


def test_fresh_questions_do_not_overwrite_the_search_of_the_daily_ones(tmp_path, monkeypatch):
    monkeypatch.setattr(te, "load", lambda name: FakeModel())
    monkeypatch.setattr(te, "searched_pieces", lambda path: PIECES)
    monkeypatch.setattr(te, "read_rows", lambda file: [{"id": "f-01", "question": "parking"}])
    monkeypatch.setattr(te, "RESULTS", tmp_path)
    te.search("trained", "pieces", "fresh_questions.csv")
    saved = te.read_json(tmp_path / "accuracy-fresh_questions-trained.json")
    assert saved["rows"][0]["found"][0] == 4
    assert [file.name for file in tmp_path.iterdir()] == ["accuracy-fresh_questions-trained.json"]
