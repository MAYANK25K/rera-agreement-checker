"""Tests for the end of the search loop: a search line that was used before stops it.

pytest runs it. In phase 7 the model often sent its first line again, and the same clauses came back.
A fake model gives prepared replies, so no server is needed.
"""

import json

import pytest

from app import checked

CLAUSES = [{"id": 1, "doc": "act-2016", "page": 1, "text": "The allottee shall pay on time."}]
NONE = "I did not find this."


@pytest.fixture
def searched(monkeypatch):
    """Runs one question with the given replies, and returns the result and the lines searched."""

    def run(*replies):
        waiting, lines = [r if isinstance(r, str) else json.dumps(r) for r in replies], []
        usage = {"prompt_tokens": 10, "completion_tokens": 5}
        monkeypatch.setattr(checked, "chat", lambda *_, **__: (waiting.pop(0), usage))
        result = checked.checked_answer(
            "Refund rate?", CLAUSES, lambda words: lines.append(words) or CLAUSES
        )
        assert not waiting
        return result, lines

    return run


def test_a_repeated_search_line_stops_the_loop(searched):
    again = {"search": "Rate of  interest."}
    result, lines = searched(NONE, {"search": "rate of interest"}, NONE, again)
    assert lines == result["searches"] == ["rate of interest"]
    assert result["status"] == "not found"


def test_the_question_itself_is_not_searched_again(searched):
    assert searched(NONE, {"search": "refund rate"})[1] == []


@pytest.mark.parametrize("line", ["?", " - ", '""', "..."])
def test_a_line_of_only_marks_is_not_searched(searched, line):
    assert searched(NONE, {"search": line})[1] == []


def test_a_line_in_hindi_is_searched(searched):
    assert searched(NONE, line := {"search": "ब्याज दर"}, NONE, line)[1] == ["ब्याज दर"]


def test_other_words_are_searched(searched):
    first, second = {"search": "rate of interest"}, {"search": "rate of refund"}
    assert len(searched(NONE, first, NONE, second, NONE)[1]) == 2
