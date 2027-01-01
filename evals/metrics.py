"""Scores for search, a check whether a gap between two versions is more than luck, and ranges.

evals/run.py calls the search scores after each search; evals/fill_readme.py calls the luck
check, and phase 8 the likely range of one score. We write them ourselves, so every number in the
results can be explained line by line, and no library changes its meaning.
"""

import math
import random

from evals.check_labels import squeeze

# A found piece is right when it holds 30 letters in a row of a label quote.
OVERLAP = 30


def label_sources(row):
    """(document, page, quote) for each source of a label row; most rows have one, some two."""
    ends = ("", "_2")
    return [
        (row["doc" + e], row["page" + e], squeeze(row["quote" + e])) for e in ends if row["doc" + e]
    ]


def is_right(piece, sources):
    """A piece is right when it is on a source page and holds part of that page's quote.
    A clause piece can run over a page end, so the page may be anywhere from page to last_page."""
    text = squeeze(piece["text"])
    last = piece.get("last_page", piece["page"])
    for doc, page, quote in sources:
        if piece["doc"] == doc and piece["page"] <= int(page) <= last:
            # Every start, because a cut can fall anywhere inside the quote.
            starts = range(max(1, len(quote) - OVERLAP + 1))
            if any(quote[n : n + OVERLAP] in text for n in starts):
                return True
    return False


def fill_budget(ranked, budget):
    """Take pieces in ranked order until `budget` tokens are used. The piece that does not fit
    is cut to the room that is left, so every way to cut gets exactly the same budget."""
    sent, used = [], 0
    for piece in ranked:
        room = budget - used
        if room <= 0:
            break
        if piece["tokens"] > room:
            keep = len(piece["text"]) * room // piece["tokens"]
            piece = piece | {"text": piece["text"][:keep], "tokens": room}
        sent.append(piece)
        used += piece["tokens"]
    return sent


def quotes_reached(sent, sources):
    """True when every label quote stands whole in one sent piece from its own page.
    This does not depend on the piece size, so two ways to cut can be compared with it."""

    def reached(doc, page, quote):
        return any(
            p["doc"] == doc
            and p["page"] <= int(page) <= p.get("last_page", p["page"])
            and quote in squeeze(p["text"])
            for p in sent
        )

    return all(reached(*source) for source in sources)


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


def ndcg_at_k(found, wanted, k):
    """Gain of the right pieces in the first k places, as a share of the best possible gain.

    A right piece at place n adds 1 / log2(n + 1), so a place near the top counts more. The best
    possible has every right piece at the top, also cut at k places.
    """
    if not wanted:
        raise ValueError("ndcg needs at least one right piece")
    gain = sum(1 / math.log2(n + 1) for n, piece in enumerate(found[:k], 1) if piece in wanted)
    best = sum(1 / math.log2(n + 1) for n in range(1, min(len(wanted), k) + 1))
    return gain / best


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


def likely_range(items, score, rounds=10_000, seed=0):
    """Likely range (95 in 100) of score(items), had other questions of the same kind come up.

    Each round draws as many items as there are, with repeats, and notes the score of the draw.
    One item can carry two marks (labeller and judge), so a paired score such as kappa stays paired.
    """
    if not items:
        raise ValueError("a range needs at least one item")
    pick = random.Random(seed).choices
    scores = sorted(score(pick(items, k=len(items))) for _ in range(rounds))
    # The same cut as bootstrap_gap: 250 draws below the range and 250 above it.
    return scores[int(rounds * 0.025)], scores[int(rounds * 0.975) - 1]
