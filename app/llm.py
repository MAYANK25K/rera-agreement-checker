"""The one door to every local model: chat, token count and embeddings.

app/answer.py, app/search.py and evals/ call it. llama.cpp and Ollama both offer a
plain HTTP API, so one small file is enough, and a model can be switched with one setting.
"""

import os
import time

import httpx

LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8080/v1")
# The model that the check of an agreement was measured with. Set it when another one is measured.
ANSWER_MODEL = os.environ.get("ANSWER_MODEL", "Qwen3.5-9B-Q4_K_M.gguf")
EMBED_URL = os.environ.get("EMBED_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "qwen3-embedding:0.6b")
# A 30,000-token prompt can take a minute on this laptop before the first word.
TIMEOUT = 300
TRIES = 3


def post(url, body):
    """Send JSON and return JSON. Try again when the server is busy or still starting."""
    for attempt in range(1, TRIES + 1):
        try:
            reply = httpx.post(url, json=body, timeout=TIMEOUT)
            reply.raise_for_status()
            return reply.json()
        except (httpx.TransportError, httpx.HTTPStatusError) as error:
            if attempt == TRIES:
                raise RuntimeError(f"the model server at {url} did not answer: {error}") from error
            time.sleep(2**attempt)


def chat(messages, max_tokens=700, **extra):
    """Return the answer text and the token counts that the server measured."""
    body = {"messages": messages, "temperature": 0, "max_tokens": max_tokens, **extra}
    reply = post(f"{LLM_URL}/chat/completions", body)
    return reply["choices"][0]["message"]["content"], reply["usage"]


def model_name(timeout=30):
    """The model file that the chat server runs now, saved with every result."""
    reply = httpx.get(f"{LLM_URL}/models", timeout=timeout)
    reply.raise_for_status()
    return reply.json()["data"][0]["id"].replace("\\", "/").rsplit("/", 1)[-1]


def answer_model_is_on():
    """A quick look, so a check without a server does not wait for three tries. Another model at
    this address, such as the judge, counts as off: it was never measured for this work."""
    try:
        return model_name(timeout=3) == ANSWER_MODEL
    except (httpx.HTTPError, ValueError, LookupError):
        return False


def count_tokens(text):
    """Count tokens with the model's own tokenizer, because letters are only a guess."""
    base = LLM_URL.removesuffix("/v1")
    return len(post(f"{base}/tokenize", {"content": text})["tokens"])


def embed(texts, model=None):
    """Return one vector for each text. `model` is for comparing embedding models."""
    body = {"model": model or EMBED_MODEL, "input": texts}
    return post(f"{EMBED_URL}/api/embed", body)["embeddings"]
