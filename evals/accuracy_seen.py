"""Counts how near the training questions of the embedding model come to a set of test questions.

Run by hand: uv run python -m evals.accuracy_seen PIECES [QUESTIONS] [BASE TRAINED]. BASE and TRAINED are
searches of these questions in evals/results/. The training used nearly every piece, so a gain could be
memory. It prints counts only, never a question or an id, and compares the gain for seen and unseen.
"""

import sys
from pathlib import Path

from evals.accuracy_rerank import DAILY, order_of
from evals.compare_late import reached
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.hidden_run import load_questions
from evals.make_links import searched_pieces
from evals.metrics import label_sources, quotes_reached
from evals.question_scores import MAIN_K
from evals.run import EVALS
from evals.training_data import CLOSE, DATA, closest, same_quote

QUOTE, QUESTION = "same quote as a training question", "close to a training question"
PIECE, UNSEEN = "a training question on the same piece", "no training question on its pieces"


def seen(row, training, by_id):
    """How much of a test question the training has met, the worst case first."""
    sources = label_sources(row)
    quotes = [row[name] for name in ("quote", "quote_2") if row[name]]
    if any(same_quote(t["quote"], quotes) for t in training):
        return QUOTE
    if closest(row["question"], [t["question"] for t in training])[0] >= CLOSE:
        return QUESTION
    trained_on = [by_id[i] for i in {t["piece"] for t in training}]
    return PIECE if any(quotes_reached(trained_on, [s]) for s in sources) else UNSEEN


def count(rows, kinds, orders, by_id):
    """Per kind: how many questions, and the whole label in the first 8 before and after training."""
    out = {}
    for kind in dict.fromkeys(kinds):
        part = [r for r, k in zip(rows, kinds, strict=True) if k == kind]
        out[kind] = {"questions": len(part)}
        for name, order in orders.items():
            marks = [reached(order[r["id"]], label_sources(r), by_id, MAIN_K) for r in part]
            out[kind][f"{name}, whole label in the first {MAIN_K}"] = sum(marks)
    return out


def main(pieces, questions=DAILY, base=None, trained=None):
    by_id = {p["id"]: p for p in searched_pieces(pieces)}
    training = [r for r in read_json(DATA)["rows"] if r["side"] == "training"]
    rows = [r for r in load_questions([EVALS / questions])[0] if label_sources(r)]
    orders = {"base": order_of(base), "trained": order_of(trained)} if base else {}
    result = count(rows, [seen(r, training, by_id) for r in rows], orders, by_id)
    # The folder is part of the name, so no other file with the same name is written over.
    name = Path(questions).with_suffix("").as_posix().replace("/", "-")
    write_json(RESULTS / f"accuracy-seen-{name}.json", result)
    for kind, counts in result.items():
        print(kind, counts)


if __name__ == "__main__":
    main(*sys.argv[1:])
