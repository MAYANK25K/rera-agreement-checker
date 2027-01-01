"""The likely range of each main score, and each default version against the one before it.

Run by hand: uv run python -m evals.score_ranges. No model. It reads the judged answer files of the
versions that became the default, the labeller's marks and, once it exists, the totals of the hidden
set, and writes evals/results/phase-8-ranges.json. With about 100 questions a range is wide.
"""

import csv
import random
from itertools import pairwise
from statistics import mean

from evals.agreement import ANSWERS, MARKS, joined
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.gate import OUTSIDE, flags, right, sure_and_wrong
from evals.metrics import bootstrap_gap, likely_range

VERSIONS = {
    "phase-2-a.json": "A: no search",
    "phase-2-b.json": "B: simple search",
    "phase-4-c.json": "C: clause pieces and a limit",
    "phase-4-c-no-limit.json": "C without the limit",
    "phase-5-answers-qwen3-gpu-k8.json": "Reranker, 8 pieces (phase 5)",
    ANSWERS: "Proof and second search (phase 7)",
    "phase-7-answers-search-no-repeat.json": "The same, without a repeated search line (phase 10, now)",
}
MEASURES = {
    "right": (right, lambda r: True),
    "confident_and_wrong": (sure_and_wrong, lambda r: True),
    "refused_and_should_not": (lambda r: r["refused"], lambda r: r["group"] != OUTSIDE),
    "refused_and_should": (lambda r: r["refused"], lambda r: r["group"] == OUTSIDE),
}


def share_range(marks):
    low, high = likely_range(marks, mean)
    return {
        "count": f"{sum(marks)}/{len(marks)}",
        "range": [round(low * 100, 1), round(high * 100, 1)],
    }


def flags_from_count(text):
    count, total = map(int, text.split("/"))
    return [1] * count + [0] * (total - count)


def unpaired_gap(a, b, rounds=10_000, seed=0):
    """Likely range of mean(a) - mean(b) for two different sets of questions: each is drawn alone."""
    pick = random.Random(seed).choices
    gaps = sorted(mean(pick(a, k=len(a))) - mean(pick(b, k=len(b))) for _ in range(rounds))
    return gaps[int(rounds * 0.025)], gaps[int(rounds * 0.975) - 1]


def compare(old, new):
    """Gaps in answers on the same questions, with the range that luck allows (paired)."""
    result = {}
    for name, test in (("right", right), ("confident_and_wrong", sure_and_wrong)):
        a, b = flags(new, test), flags(old, test)
        low, high = bootstrap_gap(a, b)
        result[f"{name}_gap"] = sum(a) - sum(b)
        result[f"{name}_range"] = [round(low * 100, 1), round(high * 100, 1)]
        result[f"{name}_proven"] = not low <= 0 <= high
    return result


def version_scores(rows):
    return {
        name: share_range([int(test(r)) for r in rows if keep(r)])
        for name, (test, keep) in MEASURES.items()
    }


def judge_against_labeller(saved):
    with MARKS.open(encoding="utf-8", newline="") as file:
        rows = joined(list(csv.DictReader(file)), saved)
    judge, labeller = [int(r["judge"]) for r in rows], [int(r["labeller"]) for r in rows]
    low, high = bootstrap_gap(judge, labeller)
    return {"judge": share_range(judge), "labeller": share_range(labeller)} | {
        "gap_range": [round(low * 100, 1), round(high * 100, 1)]
    }


def hidden_against_daily(daily_rows):
    path = RESULTS / "phase-8-hidden.json"
    totals = read_json(path) if path.exists() else {}
    if not totals.get("judged"):
        return None
    hidden, daily = flags_from_count(totals["right"]), [int(right(r)) for r in daily_rows]
    low, high = unpaired_gap(hidden, daily)
    return {"hidden": share_range(hidden), "daily": share_range(daily)} | {
        "gap_range": [round(low * 100, 1), round(high * 100, 1)]
    }


def main():
    files = {name: read_json(RESULTS / name) for name in VERSIONS}
    names = list(VERSIONS)
    pairs = [*pairwise(names), (names[0], names[-1]), (names[1], names[-1])]
    result = {
        "versions": {
            n: {"name": VERSIONS[n]} | version_scores(f["rows"]) for n, f in files.items()
        },
        "compared": {f"{a} -> {b}": compare(files[a]["rows"], files[b]["rows"]) for a, b in pairs},
        "judge_against_labeller": judge_against_labeller(files[ANSWERS]),
        "hidden_against_daily": hidden_against_daily(files[ANSWERS]["rows"]),
    }
    write_json(RESULTS / "phase-8-ranges.json", result)
    print(result["compared"])


if __name__ == "__main__":
    main()
