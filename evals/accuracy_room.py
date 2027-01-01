"""Counts from saved files how many answers each option of the accuracy round could win at most.

Run by hand: uv run python -m evals.accuracy_room PIECES. No model. An option can win an answer that is
wrong today when it sends the whole label quote and today did not. It can lose one that is right today
and would no longer get the quote. This is room, not a forecast: 22 answers are right without the quote.
"""

import statistics
import sys

from evals.accuracy_rerank import DAILY, first_lists, order_of
from evals.agreement import MARKS
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.metrics import label_sources, quotes_reached
from evals.repeated_searches import wasted_round
from evals.run import EVALS

ANSWERS, PROOF = "phase-7-answers-search.json", "phase-7-answers-proof.json"
TODAY, TRAINED = "phase-5-pool.json", "phase-10-embedding-trained.json"
LISTS = {"today": TODAY, "trained": TRAINED, "joined": f"{TODAY}+{TRAINED}"}
RERANKED = "phase-5-order-qwen3-gpu.json"
KEEPS = (8, 12, 16)
FAR = 1000


def whole_place(order, sources, by_id):
    """How many pieces from the top it takes until every label quote is whole in them, or FAR."""
    places = []
    for source in sources:
        hits = (n for n, i in enumerate(order, 1) if quotes_reached([by_id[i]], [source]))
        places.append(next(hits, FAR))
    return max(places)


def best_place(found, scores, sources, by_id):
    """The best whole_place after a rerank, when a pair without a saved score may turn out well for us:
    a label piece without one comes first, and any other piece without one comes last."""
    places = []
    for source in sources:
        hits = [i for i in found if quotes_reached([by_id[i]], [source])]
        above = [
            sum(scores.get(str(o), -1) > scores[str(i)] for o in found) if str(i) in scores else 0
            for i in hits
        ]
        places.append(min(above, default=FAR) + 1)
    return max(places)


def room(places, today, keep=8):
    """places: {question id: place}. today: {question id: judged row}."""
    sent = {i for i, place in places.items() if place <= keep}
    won = [i for i in sent if not today[i]["right"] and not today[i]["sent"]]
    lost = [i for i in places if i not in sent and today[i]["right"] and today[i]["sent"]]
    return {"whole_label_sent": len(sent), "could_win": sorted(won), "could_lose": sorted(lost)}


def search_options(rows, by_id, today):
    pairs = {r["id"]: r["original"] for r in read_json(RESULTS / "phase-6-pairs.json")["rows"]}
    label, order = {r["id"]: label_sources(r) for r in rows}, order_of(RERANKED)
    reranked = {i: whole_place(order[i], s, by_id) for i, s in label.items()}
    both = first_lists(f"{RERANKED}+{TRAINED}")
    mixed = {i: whole_place(both[i], s, by_id) for i, s in label.items()}
    out = {f"today, {k} pieces": room(reranked, today, k) for k in KEEPS}
    out |= {f"today's order joined with trained, {k} pieces": room(mixed, today, k) for k in KEEPS}
    for name, files in LISTS.items():
        found = first_lists(files)
        plain = {i: whole_place(found[i], s, by_id) for i, s in label.items()}
        best = {i: best_place(found[i], pairs[i], s, by_id) for i, s in label.items()}
        unknown = sum(str(n) not in pairs[i] for i in found for n in found[i])
        out[f"{name}, perfect reranker"] = room(plain, today, 50)
        for k in KEEPS:
            out[f"{name}, no reranker, {k} pieces"] = room(plain, today, k)
            out[f"{name}, this reranker at best, {k} pieces"] = room(best, today, k)
        out[f"{name}, perfect reranker"]["pairs_not_scored"] = unknown
    return out


def passed_by_hand(today):
    """Answers the judge failed and the labeller passed: a better app cannot win these honestly."""
    marks = {r["id"]: r["mark"] for r in read_rows(MARKS)}
    return sorted(i for i, m in today.items() if not m["right"] and marks.get(i) == "pass")


def second_search(answers, by_id):
    """What adding in place of swapping could send: the clauses of the first and of the last round."""
    first = {r["id"]: r["texts"] for r in read_json(RESULTS / PROOF)["rows"]}
    questions = {r["id"]: label_sources(r) for r in read_rows(EVALS / DAILY)}
    both = {
        r["id"]: {t["id"] for t in first[r["id"]] + r["texts"]} for r in answers if r["searches"]
    }
    sent = {i for i, p in both.items() if quotes_reached([by_id[n] for n in p], questions[i])}
    wrong = [r for r in answers if r["searches"] and not r["verdict"]["pass"]]
    return {
        "searched_again": len(both),
        "of_these_wrong": len(wrong),
        "could_win_with_both": sorted(
            r["id"] for r in wrong if r["id"] in sent and r["quote_reached"] is False
        ),
        "same_line_twice_and_wrong": [
            w["id"] for w in map(wasted_round, answers) if w and not w["right"]
        ],
    }


def sizes():
    """Tokens of the first pieces per question, and the minutes of the saved runs."""
    tokens, order = read_json(RESULTS / "phase-6-tokens.json"), order_of(RERANKED)
    sums = {k: [sum(tokens[str(i)] for i in o[:k]) for o in order.values()] for k in KEEPS}
    runs = {f: read_json(RESULTS / f) for f in (PROOF, ANSWERS)}
    return {
        "tokens": {k: {"median": statistics.median(s), "most": max(s)} for k, s in sums.items()},
        "answer_minutes": {
            f: round(sum(r["answer_seconds"] for r in run["rows"]) / run["workers"] / 60, 1)
            for f, run in runs.items()
        },
        "rerank_minutes": round(
            sum(r["seconds"] for r in read_json(RESULTS / RERANKED)["rows"]) / 60, 1
        ),
    }


def main(pieces):
    by_id = {p["id"]: p for p in searched_pieces(pieces)}
    answers = read_json(RESULTS / ANSWERS)["rows"]
    today = {r["id"]: {"right": r["verdict"]["pass"], "sent": r["quote_reached"]} for r in answers}
    marks = [(m["right"], m["sent"]) for m in today.values()]
    result = {
        "right_and_quote_sent": {f"{r}, {s}": marks.count((r, s)) for r, s in dict.fromkeys(marks)},
        "wrong_with_the_quote": sorted(i for i, m in today.items() if not m["right"] and m["sent"]),
        "wrong_without_the_quote": sorted(
            i for i, m in today.items() if not m["right"] and m["sent"] is False
        ),
        "wrong_but_passed_by_the_labeller": passed_by_hand(today),
        "options": search_options(
            [r for r in read_rows(EVALS / DAILY) if label_sources(r)], by_id, today
        ),
        "second_search": second_search(answers, by_id),
        "sizes": sizes(),
    }
    write_json(RESULTS / "accuracy-room.json", result)
    for name, o in result["options"].items():
        print(name, o["whole_label_sent"], "win", len(o["could_win"]), "lose", len(o["could_lose"]))
    print({k: v for k, v in result.items() if k != "options"})


if __name__ == "__main__":
    main(sys.argv[1])
