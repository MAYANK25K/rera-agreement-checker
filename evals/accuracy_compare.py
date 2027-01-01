"""Applies the keep rule of the accuracy round to judged answer files: today's version against new ones.

Run by hand after evals/judge.py: uv run python -m evals.accuracy_compare TODAY NEW [NEW ...], file names
in evals/results/. Name every version that was tried, also the lost ones: the luck check counts them.
No model. "keep" is the rule for the daily questions, "not_worse" the one for the fresh questions.
"""

import statistics
import sys
from pathlib import Path

from evals.compare_rerank import RESULTS, read_json, write_json
from evals.gate import OUTSIDE, flags, right, sure_and_wrong
from evals.question_scores import best_by_luck, changes
from evals.trust_scores import compare

MOST_LOST_IN_A_GROUP = 2
MOST_TIMES_SLOWER = 2


def counts(rows):
    return {
        "questions": len(rows),
        "right": sum(flags(rows, right)),
        "confident_and_wrong": sum(flags(rows, sure_and_wrong)),
        "refused_outside": sum(r["refused"] for r in rows if r["group"] == OUTSIDE),
        "whole_label_reached": sum(bool(r["quote_reached"]) for r in rows),
        "median_seconds": statistics.median(r["answer_seconds"] for r in rows),
    }


def check_same_test(today, new):
    """A missing question or other workers would make the two sides a different test."""
    if question_ids(today) != question_ids(new):
        raise SystemExit("the two files do not answer the same questions")
    if today["workers"] != new["workers"]:
        raise SystemExit("the two files were made with other workers, so the times do not compare")


def question_ids(saved):
    return sorted(r["id"] for r in saved["rows"])


def verdict(today, new, luck):
    gap, was, now = compare(today, new), counts(today["rows"]), counts(new["rows"])
    net = len(gap["won"]) - len(gap["lost"])
    not_worse = {
        "not fewer right": now["right"] >= was["right"],
        "not more confident wrong": now["confident_and_wrong"] <= was["confident_and_wrong"],
        "not fewer right refusals": now["refused_outside"] >= was["refused_outside"],
    }
    rule = not_worse | {
        "more right than luck": gap["gap_range"][0] > 0 and net > luck,
        "no group loses much": min(gap["net_by_group"].values()) >= -MOST_LOST_IN_A_GROUP,
        "not too slow": now["median_seconds"] <= MOST_TIMES_SLOWER * was["median_seconds"],
    }
    return {
        "counts": now,
        "net": net,
        "gap": gap,
        "rule": rule,
        "keep": all(rule.values()),
        "not_worse": all(not_worse.values()),
    }


def score(today, news):
    """news: {name: judged file}. The luck check is one for all of them."""
    for new in news.values():
        check_same_test(today, new)
    was = flags(today["rows"], right)
    luck = best_by_luck([changes(flags(new["rows"], right), was) for new in news.values()])
    ways = {name: verdict(today, new, luck) for name, new in news.items()}
    return {"today": counts(today["rows"]), "luck_best": luck, "ways": ways}


def main(today, *names):
    result = score(read_json(RESULTS / today), {n: read_json(RESULTS / n) for n in names})
    write_json(RESULTS / f"{Path(today).stem}-compared.json", {"against": today} | result)
    print("today", result["today"], "luck reaches", result["luck_best"])
    for name, way in result["ways"].items():
        print(
            name, way["counts"], way["rule"], "keep:", way["keep"], "not worse:", way["not_worse"]
        )


if __name__ == "__main__":
    main(*sys.argv[1:])
