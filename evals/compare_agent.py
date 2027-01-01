"""Compares the agent loop with today's checked answer on the same questions, by the rule of phase 10.

Run by hand after evals/judge.py has marked both files: uv run python -m evals.compare_agent. No model.
The rule was written before the run: more right answers than luck gives, not more confident wrong
ones, and at most twice the median time. Writes phase-10-agent-scores.json.
"""

import statistics

from evals.compare_rerank import RESULTS, read_json, write_json
from evals.run_agent import questions
from evals.trust_scores import compare

OLD, NEW = (RESULTS / f"phase-10-answers-{way}.json" for way in ("checked", "agent"))
MOST_TIMES_SLOWER = 2


def counts(rows):
    return {
        "questions": len(rows),
        "right": sum(r["verdict"]["pass"] for r in rows),
        "confident_and_wrong": sum(not r["verdict"]["pass"] and not r["refused"] for r in rows),
        "whole_label_reached": sum(bool(r["quote_reached"]) for r in rows),
        "median_seconds": statistics.median(r["answer_seconds"] for r in rows),
        "searches": sum(1 + len(r["searches"]) for r in rows),
        "cut_off_replies": sum(s["reply"] is None for r in rows for s in r["steps"]),
    }


def check_whole(rows):
    """Stops on the file of a stopped run: run_agent.py saves after every row, so it looks normal."""
    asked, answered = {q["id"] for q in questions()}, {r["id"] for r in rows}
    if asked - answered:
        raise SystemExit(f"{len(asked - answered)} of {len(asked)} questions are missing in a file")


def verdict(old, new):
    for answers in (old, new):
        check_whole(answers["rows"])
    gap = compare(old, new)
    was, now = counts(old["rows"]), counts(new["rows"])
    rule = {
        "more right answers than luck": gap["gap_range"][0] > 0,
        "not more confident wrong": now["confident_and_wrong"] <= was["confident_and_wrong"],
        "at most twice the time": now["median_seconds"]
        <= MOST_TIMES_SLOWER * was["median_seconds"],
    }
    return {"checked": was, "agent": now, "gap": gap, "rule": rule, "keep": all(rule.values())}


if __name__ == "__main__":
    result = verdict(read_json(OLD), read_json(NEW))
    write_json(RESULTS / "phase-10-agent-scores.json", result)
    print(result)
