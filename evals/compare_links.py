"""Scores a search that follows the links between the texts, against today's search without them.

Run by hand: uv run python -m evals.compare_links PIECES (the file for evals/make_links.py). It uses the
saved lists and reranker scores of phase 6, so no model runs. Ways "out" and "both" keep today's first
6 pieces and give places 7 and 8 to linked pieces. "pool" shows the most that a longer list could reach.
"""

import sys

from evals.check_labels import read_rows
from evals.compare_questions import PAIRS, TOKENS
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.links import make_links, sections_of, targets
from evals.make_links import searched_pieces
from evals.metrics import label_sources, quotes_reached
from evals.question_pools import POOLS
from evals.question_scores import MAIN_K, best_by_luck, changes, ordered, way_summary
from evals.rerank_scores import question_scores
from evals.run import EVALS

STAY = 6
WAYS = ("out", "both")


def link_maps(pieces):
    """{piece: one list of target pieces per link}, and {piece: the pieces that point to it}."""
    sections, out, back = sections_of(pieces), {}, {}
    for link in make_links(pieces):
        to = [i for i in targets(link, pieces, sections) if i != link["from"]]
        out.setdefault(link["from"], []).append(to)
        for i in to:
            back.setdefault(i, []).append(link["from"])
    return out, back


def linked(first, order, out, back, both):
    """The best linked piece per link of the pieces in `first`, in the order of those pieces. Best is
    the highest in today's order; a piece that search did not find comes after, in text order."""
    place = {i: n for n, i in enumerate(order)}
    found = []
    for i in first:
        groups = out.get(i, []) + ([back[i]] if both and i in back else [])
        found += [min(g, key=lambda x: (place.get(x, len(place)), x)) for g in groups if g]
    return [i for i in dict.fromkeys(found) if i not in first]


def with_links(order, out, back, both):
    """Today's first 6, then linked pieces for places 7 and 8, then the rest as before."""
    first = order[:STAY]
    new = linked(first, order, out, back, both)[: MAIN_K - STAY]
    return list(dict.fromkeys([*first, *new, *order]))


def longer_pool(order, out, back):
    """Today's 50 pieces and every piece linked with the first 8, for a later reranker run."""
    extra = [i for f in order[:MAIN_K] for g in [*out.get(f, []), back.get(f, [])] for i in g]
    return list(dict.fromkeys([*order, *extra]))


def label_rows():
    """Each question with a label: its row, today's order, and the pieces that have a score."""
    pools = {r["id"]: r["pools"]["baseline"] for r in read_json(POOLS)["rows"]}
    pairs = {r["id"]: r["original"] for r in read_json(PAIRS)["rows"]}
    rows = [r for r in read_rows(EVALS / "questions.csv") if label_sources(r)]
    return [(r, ordered(pools[r["id"]], pairs[r["id"]]), pairs[r["id"]]) for r in rows]


def pool_result(rows, orders, by_id):
    """The most that the longer list could reach. The reranker scores each pair alone, so new pieces
    can only push a label piece down: a question can be won only if its label was not in the 50."""

    def reached(order_of):
        return sum(
            quotes_reached([by_id[i] for i in order_of(r, o)], label_sources(r)) for r, o, _ in rows
        )

    today, longer = reached(lambda _, o: o), reached(lambda r, _: orders[r["id"]])
    return {
        "whole_label_in_the_50": today,
        "whole_label_in_the_longer_list": longer,
        "most_questions_it_can_win": longer - today,
        "pairs_without_a_score": sum(
            str(i) not in pair for r, _, pair in rows for i in orders[r["id"]]
        ),
    }


def score(pieces):
    tokens, rows = read_json(TOKENS), label_rows()
    by_id = {p["id"]: p | {"tokens": tokens[str(p["id"])]} for p in pieces}
    out, back = link_maps(pieces)

    def scores(order_of):
        ranked = [([by_id[i] for i in order_of(o)], label_sources(r)) for r, o, _ in rows]
        return [question_scores(p, s) | {"pool": quotes_reached(p, s)} for p, s in ranked]

    base = scores(list)
    per_way = {w: scores(lambda o, w=w: with_links(o, out, back, w == "both")) for w in WAYS}
    was = [b["reached"][MAIN_K] for b in base]
    luck = best_by_luck([changes([m["reached"][MAIN_K] for m in per_way[w]], was) for w in WAYS])
    groups, ids = [r["group"] for r, _, _ in rows], [r["id"] for r, _, _ in rows]
    longer = {r["id"]: longer_pool(o, out, back) for r, o, _ in rows}
    return {
        "questions": len(rows),
        "today": sum(was),
        "luck_best": luck,
        "ways": {w: way_summary(per_way[w], base, groups, ids) for w in WAYS},
        "pool": pool_result(rows, longer, by_id),
    }


if __name__ == "__main__":
    result = score(searched_pieces(sys.argv[1]))
    write_json(RESULTS / "phase-10-links-scores.json", result)
    print(result)
