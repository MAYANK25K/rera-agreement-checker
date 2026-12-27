"""Scores the phase 6 ways against the baseline, with a luck check that knows how many ways we tried.

evals/compare_questions.py calls it. Each pair (question text, piece) was scored once by the reranker,
so every pool is ordered from the same saved scores. Main score: every label quote whole in the first
8 pieces (the default since phase 5). A gap must beat the best that useless ways reach by luck.
"""

import random
import statistics

from evals.metrics import bootstrap_gap
from evals.question_methods import take_turns

MAIN_K = 8


def ordered(pool, scores):
    """Pool ids best reranker score first. A tie keeps the pool order, because sorted() is stable."""
    return sorted(pool, key=lambda i: scores[str(i)], reverse=True)


def way_orders(saved_row, pair):
    """Every pool ordered by the reranker reading the original question; a split by turns of its parts."""
    orders = {m: ordered(p, pair["original"]) for m, p in saved_row["pools"].items()}
    if saved_row["split"]:
        parts = zip(saved_row["split"], pair["parts"], strict=True)
        orders["split"] = take_turns([ordered(p["ids"], scores) for p, scores in parts])
    return orders


def changes(mine, base):
    """Per question: 1 won, -1 lost, 0 the same (True or False for "whole quote reached")."""
    return [int(m) - int(b) for m, b in zip(mine, base, strict=True)]


def best_by_luck(rows, rounds=10_000):
    """What the best of several useless ways reaches by luck, 95 times in 100.
    rows: one list of changes per way. One coin per question flips that question's change for all
    ways at once, so ways that change the same questions are not counted as independent."""
    pick = random.Random(0)
    best = []
    for _ in range(rounds):
        coin = [pick.choice((1, -1)) for _ in rows[0]]
        best.append(max(sum(c * x for c, x in zip(coin, row, strict=True)) for row in rows))
    return sorted(best)[int(rounds * 0.95)]


def net_by_group(diff, groups):
    out = {}
    for d, g in zip(diff, groups, strict=True):
        out[g] = out.get(g, 0) + d
    return out


def way_summary(mine, base, groups, ids):
    """mine, base: per question {"reached": {k: bool}, "pool": bool, "tokens": {k: n}}, same order."""
    now = [m["reached"][MAIN_K] for m in mine]
    was = [b["reached"][MAIN_K] for b in base]
    diff = changes(now, was)
    return {
        "reached": sum(now),
        "reached_in_pool": sum(m["pool"] for m in mine),
        "median_tokens": statistics.median(m["tokens"][MAIN_K] for m in mine),
        "gap": bootstrap_gap([int(x) for x in now], [int(x) for x in was]),
        "won": [i for i, d in zip(ids, diff, strict=True) if d > 0],
        "lost": [i for i, d in zip(ids, diff, strict=True) if d < 0],
        "net_by_group": net_by_group(diff, groups),
    }
