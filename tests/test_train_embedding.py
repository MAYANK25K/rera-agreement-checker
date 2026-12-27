"""Tests for the training of the embedding model: the wrong examples, the test check, and the memory.

pytest runs it. A small fake model compares common letters, so nothing is downloaded or trained.
"""

from evals.train_embedding import with_hard_wrong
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
    {"id": 1, "text": "refund within thirty days"},
    {"id": 2, "text": "again refund within thirty days"},
    {"id": 3, "text": "refund within forty days"},
    {"id": 4, "text": "parking"},
]


def row(question):
    return {"question": question, "quote": "within thirty days", "piece": 1}


def test_the_wrong_piece_is_close_but_does_not_hold_the_quote():
    out = with_hard_wrong(FakeModel(), [row("refund within thirty days when")], PIECES, ["fee"])
    assert out[0]["positive"] == PIECES[0]["text"]
    assert out[0]["negative"] == PIECES[2]["text"]


def test_a_question_close_to_a_test_question_is_dropped():
    question = "refund within thirty days when"
    assert with_hard_wrong(FakeModel(), [row(question)], PIECES, [question]) == []


def test_lora_numbers_by_hand():
    # One layer at rank 1: 3072 + 2048 + 2048 + 3072 for the attention, 3 x 4096 for the rest.
    assert lora_numbers(1) == 28 * (3072 + 2048 + 2048 + 3072 + 3 * 4096)
