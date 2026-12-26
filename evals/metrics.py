"""Scores for search: did the right pieces come back, and how high up?

evals/run.py calls these after each search. We write them ourselves, so every
number in the results can be explained line by line, and no library changes its meaning.
"""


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
