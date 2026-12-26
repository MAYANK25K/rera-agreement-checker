"""Runs one search way on every question and turns the answers into scores.

evals/compare_search.py calls it. A "way" is a function (question, vector) -> pieces, best first.
Scores: does every label quote reach the model whole inside 1,500 or 3,000 tokens (as in phase 3),
is it in the first 40 pieces (the list a reranker would read), and is a right piece among the first 5.
"""

import re
import statistics
import time

from app.search import POOL
from evals.compare_cuts import by_group, count
from evals.metrics import fill_budget, is_right, label_sources, quotes_reached

BUDGETS = (1500, 3000)
# "Order 38/2022" and "Circular 36/2021" written as number and year. Section numbers are not counted.
NAMED = re.compile(r"\b(order|circular)\s*(no\.?\s*)?\d+[A-Z]?\s*/\s*\d{4}", re.IGNORECASE)


def measure(method, questions, vectors, tokens):
    """Run one way on every question. Time is the search alone, not the embedding of the question."""
    rows = []
    for row, vector in zip(questions, vectors, strict=True):
        start = time.perf_counter()
        ranked = method(row["question"], vector)
        ms = (time.perf_counter() - start) * 1000
        sized = [piece | {"tokens": tokens(piece)} for piece in ranked]
        sources = label_sources(row)
        reached = {str(b): quotes_reached(fill_budget(sized, b), sources) for b in BUDGETS}
        # "pool": the first POOL pieces, whatever their size. A reranker (phase 5) reads this list.
        reached["pool"] = quotes_reached(ranked[:POOL], sources)
        rows.append(
            {
                "id": row["id"],
                "group": row["group"],
                "named": bool(NAMED.search(row["question"])),
                "sourced": bool(sources),
                "ms": round(ms, 1),
                "returned": len(ranked),
                "top_score": ranked[0].get("score") if ranked else None,
                "top5": [piece["id"] for piece in ranked[:5]],
                "hit5": any(is_right(piece, sources) for piece in ranked[:5]),
                "reached": reached,
                # A list that ends before the biggest budget is full would count against its way.
                "short_pool": sum(piece["tokens"] for piece in sized) < max(BUDGETS),
            }
        )
    return rows


def by_group_of(rows, budget):
    return by_group([r | {"reached": {budget: r["reached"][str(budget)]}} for r in rows], budget)


def summarize(rows):
    sourced = [r for r in rows if r["sourced"]]
    named = [r for r in sourced if r["named"]]

    def reached(b):
        return lambda r: r["reached"][str(b)]

    return {
        "median_ms": statistics.median(r["ms"] for r in rows),
        "mean_returned": round(statistics.mean(r["returned"] for r in rows), 1),
        "short_pool": sum(r["short_pool"] for r in sourced),
        "hit_at_5": count(sourced, lambda r: r["hit5"]),
        **{f"reached_{b}": count(sourced, reached(b)) for b in (*BUDGETS, "pool")},
        "by_group_1500": by_group_of(sourced, 1500),
        "named_papers": {
            "hit_at_5": count(named, lambda r: r["hit5"]),
            **{f"reached_{b}": count(named, reached(b)) for b in BUDGETS},
        },
        "rows": rows,
    }
