"""Puts the measures of phase 7 side by side: right facts, quotes, and refusals, old against new.

Run by hand: uv run python -m evals.trust_scores PIECES|db ANSWERS [ANSWERS ...], oldest first, each
marked by evals/judge.py and evals/judge_quotes.py. Each file is compared with the one before it, so
one change is measured at a time, and the last with the first. No model. Writes phase-7-scores.json.
"""

import sys
from itertools import pairwise
from pathlib import Path

from app.replaced import load_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.metrics import bootstrap_gap
from evals.question_scores import changes, net_by_group
from evals.quote_failures import facts_of, piece_texts
from evals.quote_measures import count_answers

OUTSIDE = "not in the documents"


def share(marks):
    marks = list(marks)
    return f"{sum(marks)}/{len(marks)}"


def file_scores(saved, pieces, rows):
    """Refusing is right only for questions that the documents do not answer; "not sure" is a refusal."""
    answers = saved["rows"]
    return {
        "right": share(r["verdict"]["pass"] for r in answers),
        "confident_and_wrong": sum(not r["verdict"]["pass"] and not r["refused"] for r in answers),
        "quotes_support_the_answer": share(
            r["support"]["pass"] for r in answers if r.get("support")
        ),
        "refused_and_should": share(r["refused"] for r in answers if r["group"] == OUTSIDE),
        "refused_and_should_not": share(r["refused"] for r in answers if r["group"] != OUTSIDE),
        "not_sure": sum(r.get("status") == "not sure" for r in answers),
        "searched_again": sum(bool(r.get("searches")) for r in answers),
    } | count_answers(facts_of(saved, pieces, rows))


def compare(old, new):
    """Right answers of two files on the same questions, with the range that luck allows."""
    was = {r["id"]: r["verdict"]["pass"] for r in old["rows"]}
    now = {r["id"]: r["verdict"]["pass"] for r in new["rows"]}
    ids = list(was)
    diff = changes([now[i] for i in ids], [was[i] for i in ids])
    groups = [r["group"] for r in old["rows"]]
    return {
        "gap_range": bootstrap_gap([int(now[i]) for i in ids], [int(was[i]) for i in ids]),
        "won": [i for i, d in zip(ids, diff, strict=True) if d > 0],
        "lost": [i for i, d in zip(ids, diff, strict=True) if d < 0],
        "net_by_group": net_by_group(diff, groups),
    }


def main(source, *paths):
    files = {Path(p).name: read_json(p) for p in paths}
    names, rows = list(files), load_rows()
    # With two files the step and "first to last" are the same pair; fromkeys keeps it once.
    pairs = dict.fromkeys([*pairwise(names), (names[0], names[-1])])
    result = {
        "files": {n: file_scores(f, piece_texts(f, source), rows) for n, f in files.items()},
        "compared": {f"{a} -> {b}": compare(files[a], files[b]) for a, b in pairs},
    }
    write_json(RESULTS / "phase-7-scores.json", result)
    for part in result.values():
        for name, scores in part.items():
            print(name, scores)


if __name__ == "__main__":
    main(*sys.argv[1:])
