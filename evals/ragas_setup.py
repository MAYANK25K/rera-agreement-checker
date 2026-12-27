"""Sets Ragas up to talk only to our own judge server, with every outside channel turned off.

evals/ragas_run.py imports it. Ragas reads its own setting once, so the settings are made when this
file is imported, and Ragas itself is imported only inside make_metrics, after them.
"""

import os

import httpx

from app import llm

QUIET = {"RAGAS_DO_NOT_TRACK": "true"}
QUIET |= dict.fromkeys(("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2"), "false")
QUIET |= dict.fromkeys(("HF_HUB_OFFLINE", "HF_HUB_DISABLE_TELEMETRY", "DO_NOT_TRACK"), "1")
os.environ.update(QUIET)

SIZES = []
REPLY_TOKENS = 1024  # the default of Ragas 0.4.4


def remember_size(response):
    """Notes prompt plus reply of every request, so the server can be sized from real numbers."""
    response.read()
    SIZES.append((response.json().get("usage") or {}).get("total_tokens", 0))


def make_metrics(model):
    """The three metrics, with a plain client to our own server."""
    from openai import OpenAI
    from ragas.llms import llm_factory
    from ragas.metrics.collections import ContextRecall, FactualCorrectness, Faithfulness

    http = httpx.Client(timeout=llm.TIMEOUT, event_hooks={"response": [remember_size]})
    client = OpenAI(base_url=llm.LLM_URL, api_key="local", http_client=http, max_retries=1)
    judge = llm_factory(model, client=client, temperature=0.0, max_tokens=REPLY_TOKENS)
    return {
        "faithfulness": Faithfulness(llm=judge),
        # recall is tp / (tp + fn) in the 0.4.4 source: tp = answer claims the facts support, fn =
        # fact claims the answer does not support. Of the three modes it is the nearest to our rule.
        "factual_correctness": FactualCorrectness(llm=judge, mode="recall"),
        "context_recall": ContextRecall(llm=judge),
    }
