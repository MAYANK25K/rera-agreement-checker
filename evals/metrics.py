"""Scores for search, and a check whether a gap between two versions is more than luck.

evals/run.py calls the search scores after each search; evals/fill_readme.py calls the luck
check. We write them ourselves, so every number in the results can be explained line by line,
and no library changes its meaning.
"""

import random


def recall_at_k(found, wanted, k):
    """Share of the right pieces that are in the first k places of the found list.

    found is the ranked list of piece ids, best first. wanted is the set of right ids.
    """
    if not wanted:
        # Without a right piece the share is 0 divided by 0. The caller must skip the question.
        raise ValueError("recall needs at least one right piece")
    return len(wanted & set(found[:k])) / len(wanted)


def mrr(runs):
    """Mean reciprocal rank: the mean of 1 / place of the first right piece.

    runs is a list of (found, wanted) pairs, one per question. A question whose
    right piece never comes back adds 0.
    """
    if not runs:
        raise ValueError("mrr needs at least one question")
    total = 0.0
    for found, wanted in runs:
        place = next((n for n, piece in enumerate(found, 1) if piece in wanted), None)
        total += 1 / place if place else 0.0
    return total / len(runs)


def bootstrap_gap(a, b, rounds=10_000, seed=0):
    """Likely range (95 in 100) of the gap in right answers between A and B.

    a and b hold 1 (right) or 0 (wrong) for the same questions in the same order. Each round
    draws as many questions as there are, with repeats, and notes mean(a) - mean(b) on them.
    """
    if len(a) != len(b) or not a:
        raise ValueError("both sides need the same questions")
    # Paired: one draw picks the same question for both sides, so easy questions help both.
    pick = random.Random(seed).choices
    places = range(len(a))
    gaps = sorted(
        sum(a[n] - b[n] for n in sample) / len(a)
        for sample in (pick(places, k=len(a)) for _ in range(rounds))
    )
    return gaps[int(rounds * 0.025)], gaps[int(rounds * 0.975) - 1]
