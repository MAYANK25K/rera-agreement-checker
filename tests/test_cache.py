"""Tests for the memory of equal questions: what counts as equal, and when it forgets.

pytest runs it. A counter stands in for the slow answer, so no server is needed.
"""

import pytest

from app.cache import cached


@pytest.fixture
def memory():
    asked, state = [], {"documents": "a"}
    ask = cached(lambda q: asked.append(q) or f"answer {len(asked)}", lambda: state["documents"], 2)
    return ask, asked, state


def test_an_equal_question_is_answered_once(memory):
    ask, asked, _ = memory
    assert ask("What is carpet area?") == ask("  what is  Carpet area ") == "answer 1"
    assert len(asked) == 1


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("Refund in 30 days?", "Refund in 45 days?"),
        ("Is 1.5% right?", "Is 15% right?"),
        ("Before the certificate?", "After the certificate?"),
        # Same letters, other vowel signs: a rule on whole words would drop the signs.
        ("कि", "का"),
    ],
)
def test_other_words_are_another_question(memory, one, other):
    ask, asked, _ = memory
    assert ask(one) != ask(other)
    assert len(asked) == 2


def test_changed_documents_empty_the_memory(memory):
    ask, _asked, state = memory
    ask("Fee?")
    state["documents"] = "b"
    assert ask("Fee?") == "answer 2"


def test_the_oldest_question_leaves_when_it_is_full(memory):
    ask, asked, _ = memory
    for question in ("one", "two", "one", "three", "one", "two"):
        ask(question)
    assert asked == ["one", "two", "three", "two"]
