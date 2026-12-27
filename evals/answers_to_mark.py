"""Writes 100 answers of the final phase 7 version for a labeller to mark in phase 8.

Run by hand: uv run python -m evals.answers_to_mark ANSWERS. ANSWERS is a saved answer file in
evals/results/. The 100 questions are drawn with a fixed seed, so the draw can be repeated. Only
id, question, facts, label quote and answer go out: the labeller must not see the judge's verdict.
"""

import csv
import random
import sys
from pathlib import Path

from evals.check_labels import read_rows
from evals.compare_rerank import read_json

EVALS = Path(__file__).parent
OUT = EVALS.parent / "private" / "answers_to_mark.csv"
SEED = 7
COUNT = 100


def rows_to_mark(saved, labels, count=COUNT, seed=SEED):
    """`count` rows drawn with `seed`, in the order of questions.csv."""
    answers = {r["id"]: r["answer"] for r in saved["rows"]}
    chosen = set(random.Random(seed).sample([row["id"] for row in labels], count))
    return [
        {
            "id": row["id"],
            "question": row["question"],
            "facts": row["facts"],
            "quote": "\n\n".join(q for q in (row["quote"], row["quote_2"]) if q),
            "answer": answers[row["id"]],
        }
        for row in labels
        if row["id"] in chosen
    ]


def main(path):
    rows = rows_to_mark(read_json(path), read_rows(EVALS / "questions.csv"))
    with OUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} answers from {Path(path).name} written to {OUT}")


if __name__ == "__main__":
    main(*sys.argv[1:])
