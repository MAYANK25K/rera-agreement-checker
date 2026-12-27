"""Checks the training questions by code, and sets some pieces apart for a look while training.

Run by hand: uv run python -m evals.training_data PIECES. It reads phase-10-training-raw.jsonl and writes
phase-10-training.json with the good questions and a count of the dropped ones. A question goes out when
its quote is not in the piece, when it is close to one of the 110 test questions or has the same quote as
one, or when it comes twice.
"""

import sys
from collections import Counter

from app.quotes import quote_problem
from app.replaced import squeeze
from evals.check_labels import read_rows
from evals.closeness import share_of_words, topic_overlap
from evals.compare_rerank import RESULTS, write_json
from evals.make_links import searched_pieces
from evals.make_training_questions import RAW, read_lines
from evals.run import EVALS

DATA = RESULTS / "phase-10-training.json"
# Written before any training question existed. Strict on purpose: a lost question costs little, a
# test question inside the training would make the score worthless.
CLOSE = 0.6
TWICE = 0.8
# Every tenth piece is for validation. Whole pieces, so no text stands on both sides.
APART = 10


def closest(question, others):
    """The highest closeness to any other question, and that question."""
    scores = [(max(share_of_words(question, o), topic_overlap(question, o)), o) for o in others]
    return max(scores, default=(0.0, ""))


def same_quote(quote, labels):
    """True when one text holds the other. Then the answer is that of a test question, and only the
    question has new words."""
    letters = squeeze(quote).lower()
    others = [squeeze(label).lower() for label in labels]
    return any(letters in other or other in letters for other in others)


def problem(row, piece, tests, labels, kept):
    if quote_problem(row["quote"], piece["text"]):
        return "quote not in the piece"
    if closest(row["question"], tests)[0] >= CLOSE:
        return "close to a test question"
    if same_quote(row["quote"], labels):
        return "same quote as a test question"
    if any(share_of_words(row["question"], k["question"]) >= TWICE for k in kept):
        return "comes twice"
    return ""


def clean(lines, pieces, tests, labels=()):
    """The good questions with their piece and side, and why the others were dropped."""
    kept, dropped = [], Counter()
    for line in lines:
        if line["questions"] is None:
            dropped["reply cut off"] += 1
            continue
        for row in line["questions"]:
            why = problem(row, pieces[line["piece"]], tests, labels, kept)
            if why:
                dropped[why] += 1
                continue
            side = "validation" if line["piece"] % APART == 0 else "training"
            kept.append({"piece": line["piece"], "side": side} | row)
    return kept, dropped


def main(path):
    pieces = {p["id"]: p for p in searched_pieces(path)}
    asked = read_rows(EVALS / "questions.csv")
    labels = [r[name] for r in asked for name in ("quote", "quote_2") if r[name]]
    rows, dropped = clean(read_lines(RAW), pieces, [r["question"] for r in asked], labels)
    sides = Counter(row["side"] for row in rows)
    result = {"close_limit": CLOSE, "sides": sides, "dropped": dropped, "rows": rows}
    write_json(DATA, result)
    print(dict(sides), dict(dropped))


if __name__ == "__main__":
    main(sys.argv[1])
