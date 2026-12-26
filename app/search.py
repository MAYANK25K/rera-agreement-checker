"""Finds the pieces whose meaning is closest to a question.

evals/run.py calls it for starting point B. The vectors stay in a Python list and the
search compares the question with every piece, because 600 pieces need no database yet.
"""

import math

from app.llm import embed

TOP = 5
BATCH = 32
# The model card of Qwen3-Embedding asks for a one-line task before each question, not before pieces.
TASK = "Given a question about real estate rules in Maharashtra, retrieve passages that answer it"


def cosine(a, b):
    """How close two vectors point, from -1 to 1. Length does not matter, only direction."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def top_k(question_vector, vectors, k=TOP):
    """Return the places of the k closest vectors, closest first."""
    scores = [cosine(question_vector, vector) for vector in vectors]
    return sorted(range(len(vectors)), key=lambda n: scores[n], reverse=True)[:k]


def embed_pieces(pieces):
    """One vector per piece, sent in small batches so one request never gets too large."""
    texts = [piece["text"] for piece in pieces]
    return [vector for n in range(0, len(texts), BATCH) for vector in embed(texts[n : n + BATCH])]


def question_vector(question):
    return embed([f"Instruct: {TASK}\nQuery:{question}"])[0]


def search(question, vectors, k=TOP):
    """Return the places of the k pieces closest to the question."""
    return top_k(question_vector(question), vectors, k)
