"""Finds the pieces closest to a question: by meaning, by words, or by both joined together.

evals/run.py uses the in-memory part (starting point B). evals/compare_search.py and later phases
use the database part. Meaning search is good at other words for the same idea. Word search (BM25)
is good at names and numbers such as "Order 38/2022". join_lists puts the two lists together.
"""

import math

from psycopg.rows import dict_row

from app.llm import embed

TOP = 5
BATCH = 32
# How many pieces each list gives to the join, so a piece low in one list can still count.
POOL = 40
# How many pieces a reranker reads (phase 5). The brief says the top 50.
RERANK_POOL = 50
# The model card of Qwen3-Embedding asks for a one-line task before each question, not before pieces.
TASK = "Given a question about real estate rules in Maharashtra, retrieve passages that answer it"
# NOT USED BY THE DEFAULT since phase 5: with the limit off C answered more questions right (fix 26).
# Kept only so evals/run_c.py repeats phase 4.
# Below this best cosine we say "not found". Chosen on the 98 daily questions that the documents
# answer and the 10 that they cannot (evals/results/phase-4-failures.json, limit_meaning.all).
# Fitted to qwen3-embedding:0.6b with the line above; another model needs its own limit.
NOT_FOUND_BELOW = 0.566
COLUMNS = "id, doc, clause, page, last_page, text"


def cosine(a, b):
    """How close two vectors point, from -1 to 1. Length does not matter, only direction."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def top_k(question_vector, vectors, k=TOP):
    """Return the places of the k closest vectors, closest first."""
    scores = [cosine(question_vector, vector) for vector in vectors]
    return sorted(range(len(vectors)), key=lambda n: scores[n], reverse=True)[:k]


def embed_pieces(pieces, model=None):
    """One vector per piece, sent in small batches so one request never gets too large."""
    texts = [piece["text"] for piece in pieces]
    return [v for n in range(0, len(texts), BATCH) for v in embed(texts[n : n + BATCH], model)]


def question_vector(question):
    return embed([f"Instruct: {TASK}\nQuery:{question}"])[0]


def search(question, vectors, k=TOP):
    """Return the places of the k pieces closest to the question."""
    return top_k(question_vector(question), vectors, k)


def find(conn, sql, params):
    with conn.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(sql, params).fetchall()


def meaning_search(conn, vector, docs, k=TOP):
    """The k pieces of `docs` closest in meaning, closest first. `score` is the cosine, as in cosine()."""
    sql = (
        f"SELECT {COLUMNS}, 1 - (embedding <=> %(v)s::vector) AS score FROM pieces"
        " WHERE doc = ANY(%(docs)s) AND embedding IS NOT NULL"
        " ORDER BY embedding <=> %(v)s::vector LIMIT %(k)s"
    )
    return find(conn, sql, {"v": str(vector), "docs": docs, "k": k})


def word_search(conn, question, docs, k=TOP):
    """The k pieces of `docs` with the best BM25 score for the words of the question. A piece
    needs only one word in common (|||). Rare words weigh more than common ones."""
    sql = (
        f"SELECT {COLUMNS}, pdb.score(id) AS score FROM pieces"
        " WHERE text ||| %(q)s AND doc = ANY(%(docs)s)"
        # The id breaks a tie, because equal scores come back in any order otherwise.
        " ORDER BY pdb.score(id) DESC, id LIMIT %(k)s"
    )
    return find(conn, sql, {"q": question, "docs": docs, "k": k})


def join_lists(lists, k=60):
    """Reciprocal Rank Fusion. Each list is piece ids, best first. A piece gets 1 / (k + place)
    from every list it is in, and the sums decide. Places can be compared across searches;
    cosine and BM25 scores cannot. k = 60 is the usual start value, and we did not tune it.
    A tie goes to the piece that came first in the first list."""
    score = {}
    for ranked in lists:
        for place, piece_id in enumerate(dict.fromkeys(ranked), 1):
            score[piece_id] = score.get(piece_id, 0) + 1 / (k + place)
    # sorted() keeps the order of equal items, also with reverse=True.
    return sorted(score, key=score.get, reverse=True)


def join_pieces(lists, k=None):
    """join_lists for lists of pieces (dicts with an id). Gives the first k joined pieces, or all."""
    by_id = {piece["id"]: piece for ranked in lists for piece in ranked}
    joined = join_lists([[piece["id"] for piece in ranked] for ranked in lists])
    return [by_id[piece_id] for piece_id in joined[:k]]


def nothing_fits(found):
    """True when no piece came back or the best one is too far from the question: the answer
    should be "I did not find this", and no text should go to the model."""
    return not found or found[0]["score"] < NOT_FOUND_BELOW
