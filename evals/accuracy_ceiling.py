"""Makes an order with the right pieces first: how many answers would be right with a perfect search?

This is a diagnosis and not a way to keep. It reads the labels, which the app never has.
Run by hand: uv run python -m evals.accuracy_ceiling PIECES [TODAY]. The pieces that hold the label
quotes come first, then today's order. evals/accuracy_answers.py takes the file as ORDER. No model runs here.
"""

import sys

from evals.accuracy_rerank import DAILY, order_of
from evals.check_labels import read_rows
from evals.compare_late import reached
from evals.compare_rerank import RESULTS, write_json
from evals.make_links import searched_pieces
from evals.metrics import is_right, label_sources, quotes_reached
from evals.question_scores import MAIN_K
from evals.run import EVALS

TODAY = "phase-5-order-qwen3-gpu.json"


def holders(source, pieces):
    """The pieces with the whole quote. When a cut runs through the quote, those with a part of it."""
    whole = [p["id"] for p in pieces if quotes_reached([p], [source])]
    return whole or [p["id"] for p in pieces if is_right(p, [source])]


def right_first(row, order, pieces):
    """Today's order with the pieces of the label in front, each piece once."""
    right = [i for source in label_sources(row) for i in holders(source, pieces)]
    return list(dict.fromkeys(right + order))


def count_reached(orders, rows, by_id):
    return sum(reached(orders[r["id"]], label_sources(r), by_id, MAIN_K) for r in rows)


def main(path, today=TODAY):
    pieces, old = searched_pieces(path), order_of(today)
    rows, by_id = read_rows(EVALS / DAILY), {p["id"]: p for p in pieces}
    new = {r["id"]: right_first(r, old[r["id"]], pieces) for r in rows}
    labelled = [r for r in rows if label_sources(r)]
    result = {
        "what": "diagnosis with the labels, not a way to keep",
        "questions": DAILY,
        "after": today,
        "questions_with_a_label": len(labelled),
        f"whole_label_in_the_first_{MAIN_K}": count_reached(new, labelled, by_id),
        f"today_whole_label_in_the_first_{MAIN_K}": count_reached(old, labelled, by_id),
    }
    print(result)
    result["rows"] = [{"id": i, "order": order} for i, order in new.items()]
    write_json(RESULTS / "accuracy-order-ceiling.json", result)


if __name__ == "__main__":
    main(*sys.argv[1:])
