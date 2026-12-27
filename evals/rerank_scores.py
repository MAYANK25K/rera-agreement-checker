"""Scores for one ordered list of pieces per question: the same scores for every way to order them.

evals/compare_rerank.py calls it for the search order (no reranker) and for each reranker. Per
question: place of the first right piece, reciprocal rank, nDCG at 5, a right piece in the first 5,
and for K pieces sent to the model: is every label quote whole in them, and how many tokens that took.
"""

import statistics

from app.search import TOP
from evals.metrics import is_right, ndcg_at_k, quotes_reached

# How many pieces go to the model. 5 is what starting point B sent.
KS = (1, 2, 3, 5, 8)


def question_scores(ranked, sources, ks=KS):
    """ranked: pieces best first, each with `tokens`. sources: as label_sources gives them."""
    right = [is_right(piece, sources) for piece in ranked]
    place = right.index(True) + 1 if True in right else None
    wanted = {piece["id"] for piece, ok in zip(ranked, right, strict=True) if ok}
    found = [piece["id"] for piece in ranked]
    return {
        "place": place,
        "rr": 1 / place if place else 0.0,
        "ndcg5": ndcg_at_k(found, wanted, TOP) if wanted else 0.0,
        "hit5": bool(place and place <= TOP),
        "reached": {k: quotes_reached(ranked[:k], sources) for k in ks},
        "tokens": {k: sum(piece["tokens"] for piece in ranked[:k]) for k in ks},
    }


def summarize(rows, ks=KS):
    """rows: question_scores results of the questions that have a source."""
    return {
        "questions": len(rows),
        "mrr": statistics.mean(r["rr"] for r in rows),
        "ndcg5": statistics.mean(r["ndcg5"] for r in rows),
        "hit5": sum(r["hit5"] for r in rows),
        "reached": {k: sum(r["reached"][k] for r in rows) for k in ks},
        "median_tokens": {k: statistics.median(r["tokens"][k] for r in rows) for k in ks},
    }
