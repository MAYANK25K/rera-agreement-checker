"""Shows what a cache for similar questions would answer wrongly: pairs that look alike and differ.

Run by hand: uv run python -m evals.similar_cache words|vectors. "words" needs no model, "vectors" needs
Ollama. evals/cache_pairs.csv was written before any score was seen. A cache gives the old answer when
two questions score at or above a limit, so each limit has wrong hits and useful hits.
"""

import sys

from app.search import cosine, question_vector
from evals.check_labels import read_rows
from evals.closeness import share_of_words
from evals.compare_rerank import RESULTS, write_json
from evals.run import EVALS

PAIRS = EVALS / "cache_pairs.csv"
LOOK_ALIKE, SAME = "look-alike", "same"
LIMITS = (0.7, 0.75, 0.8, 0.85, 0.9, 0.95)
# The rule written before the scores: no wrong hit, and at least half of the same questions found.
SHARE_FOUND = 0.5


def by_vectors(a, b):
    return cosine(question_vector(a), question_vector(b))


SCORERS = {"words": share_of_words, "vectors": by_vectors}


def hits(rows, limit):
    """Wrong hits are look-alike pairs at or above the limit, useful hits are pairs that mean the same."""
    over = [r for r in rows if r["score"] >= limit]
    return {
        "limit": limit,
        "wrong": sum(r["kind"] == LOOK_ALIKE for r in over),
        "useful": sum(r["kind"] == SAME for r in over),
    }


def report(rows):
    """A limit without a wrong hit must lie above the closest look-alike pair."""
    highest = max(r["score"] for r in rows if r["kind"] == LOOK_ALIKE)
    same = [r["score"] for r in rows if r["kind"] == SAME]
    above = sum(score > highest for score in same)
    return {
        "look_alike_pairs": len(rows) - len(same),
        "same_pairs": len(same),
        "closest_look_alike": round(highest, 3),
        "same_pairs_above_it": above,
        "keep": above >= SHARE_FOUND * len(same),
        "limits": [hits(rows, limit) for limit in LIMITS],
    }


def scored(pairs, scorer):
    keep = ("id", "kind", "question_a", "question_b", "answer_a", "answer_b")
    rows = [
        {k: p[k] for k in keep} | {"score": scorer(p["question_a"], p["question_b"])} for p in pairs
    ]
    return sorted(rows, key=lambda r: r["score"], reverse=True)


def main(way):
    rows = scored(read_rows(PAIRS), SCORERS[way])
    result = {"way": way} | report(rows)
    write_json(RESULTS / f"phase-10-similar-cache-{way}.json", result | {"rows": rows})
    print(result)
    for r in rows[:5]:
        print(round(r["score"], 3), r["kind"], "|", r["question_a"], "|", r["question_b"])


if __name__ == "__main__":
    main(sys.argv[1])
