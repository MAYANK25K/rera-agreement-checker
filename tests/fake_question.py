"""Fakes for the tests of POST /ask: a search, a database and a model that all work.

tests/test_question.py and tests/test_question_errors.py use them. A test replaces the one part
that it wants to break, so no server and no database are needed.
"""

import json
from contextlib import nullcontext

import pytest
from fastapi.testclient import TestClient

from app import ask, checked, llm, main, question, upload

WORDS = "within forty-five days of the change"
CLAUSES = [
    {"id": 1, "doc": "act-2016", "page": 14, "last_page": 14, "text": "Some other rule."},
    {"id": 2, "doc": "rules-2017", "page": 99, "last_page": 100, "text": f"Money back {WORDS}."},
]
client = TestClient(main.app)


class Rules:
    """A database that holds the rules, or none of them."""

    def __init__(self, loaded=True):
        self.loaded = loaded

    def execute(self, _):
        return self

    def fetchone(self):
        return (self.loaded,)


@pytest.fixture(autouse=True)
def parts(monkeypatch):
    """Every outside part as a fake that works. A test replaces the one that it breaks."""
    upload.recent.clear()
    upload.asked.clear()
    monkeypatch.setattr(llm, "answer_model_is_on", lambda: True)
    monkeypatch.setattr(question, "connect", lambda: nullcontext(Rules()))
    monkeypatch.setattr(ask, "question_vector", lambda words: [0.0])
    monkeypatch.setattr(ask, "meaning_search", lambda *_: CLAUSES)
    monkeypatch.setattr(ask, "server_scorer", lambda url: lambda words, texts: [0.0] * len(texts))


def model_says(monkeypatch, *replies):
    left = list(replies)
    usage = {"prompt_tokens": 1, "completion_tokens": 1}
    monkeypatch.setattr(checked, "chat", lambda *_, **__: (left.pop(0), usage))


def proof(number=2, quote=WORDS):
    return json.dumps({"quotes": [{"clause": number, "quote": quote}], "clauses_fit": True})


def send(words="Refund kab milega?"):
    return client.post("/ask", json={"question": words})
