"""Tests that the check of an agreement uses only the model that it was measured with.

pytest runs it without a server. Another model can run at the same address, for example the judge
of the evals, and it must never get the clauses of a user.
"""

import httpx
import pytest

from app import check, llm


def serve(monkeypatch, body, status=200):
    request = httpx.Request("GET", "http://test")
    reply = httpx.Response(status, json=body, request=request)
    monkeypatch.setattr(httpx, "get", lambda *_, **__: reply)


@pytest.mark.parametrize(
    ("name", "on"),
    [
        (f"C:/models/{llm.ANSWER_MODEL}", True),
        (f"C:\\models\\{llm.ANSWER_MODEL}", True),
        ("C:/models/gemma-4-12B-it-qat-UD-Q4_K_XL.gguf", False),
        ("Qwen3.5-4B-Q4_K_M.gguf", False),
    ],
)
def test_only_the_expected_model_counts_as_on(monkeypatch, name, on):
    serve(monkeypatch, {"data": [{"id": name}]})
    assert llm.answer_model_is_on() is on


@pytest.mark.parametrize(("body", "status"), [({}, 200), ({"data": []}, 200), ({}, 503)])
def test_a_strange_or_starting_server_counts_as_off(monkeypatch, body, status):
    serve(monkeypatch, body, status)
    assert llm.answer_model_is_on() is False


def test_without_a_server_the_result_is_that_of_code(monkeypatch):
    monkeypatch.setattr(llm, "LLM_URL", "http://127.0.0.1:9/v1")
    file = "evals/agreements/made/made-09.pdf"
    assert check.check_agreement(file, use_model=True) == check.check_agreement(file, False)
