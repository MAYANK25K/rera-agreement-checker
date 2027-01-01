"""An odd reply of the model server must never lose the result of code (review B3).

pytest runs it with fake replies: no content, a JSON list, no token counts. Before the fix each of
them ended the whole check with an error 500, although code alone had a result.
"""

import pytest

from app import check, llm, read_clause
from evals.safety_cases import FORM

LIFTS = ("at his own cost.", "at his own cost. This does not cover lifts and pumps.")
USAGE = {"prompt_tokens": 1, "completion_tokens": 1}


def rows(use_model):
    text = {n: page.replace(*LIFTS) for n, page in FORM.items()}
    return {row["clause"]: row for row in check.check_pages(text, use_model)}


@pytest.mark.parametrize(
    ("text", "usage"),
    [(None, USAGE), ("[1, 2]", USAGE), ('{"reason": "x", "quote": "y", "label": "differs"}', {})],
    ids=["no content", "a list", "no token counts"],
)
def test_an_odd_reply_keeps_the_result_of_code(monkeypatch, text, usage):
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(read_clause, "chat", lambda *_, **__: (text, usage))
    assert rows(True) == rows(False)


def test_a_quote_in_other_capitals_keeps_its_page(monkeypatch):
    """Review B4: the quote check allows other capitals and "...", the page search did not."""
    reply = (
        '{"reason": "x", "quote": "THIS does not cover ... lifts and pumps.", "label": "differs"}'
    )
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(read_clause, "chat", lambda *_, **__: (reply, USAGE))
    found = rows(True)["defects"]
    assert (found["label"], found["page"]) == ("differs", 2)
