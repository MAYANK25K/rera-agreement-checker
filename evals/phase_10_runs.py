"""Puts the two phase 10 results that need a model run into words: the agent loop, and the stop for a
repeated search line.

evals/phase_10_tables.py and evals/fill_readme.py call it, for the README and docs/fixes.md. A file that
is missing, or that the judge has not marked yet, is "not run yet". The rules were written before the runs.
"""

import json

from evals.compare_agent import verdict
from evals.gate import compare as worse_than
from evals.gate import right, sure_and_wrong
from evals.metrics import bootstrap_gap
from evals.run import EVALS

RESULTS = EVALS / "results"
AGENT_START, AGENT_END = "<!-- agent loop: start -->", "<!-- agent loop: end -->"
STOP_START, STOP_END = "<!-- repeated line: start -->", "<!-- repeated line: end -->"
NOT_RUN = "not run yet"
AGENT = "The model decides how often to search"


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def judged(name):
    """An answer file with a verdict for every row, else None."""
    saved = load(name) if (RESULTS / name).exists() else None
    return saved if saved and all("verdict" in r for r in saved["rows"]) else None


def points(gap):
    return " to ".join(f"{round(x * 100, 1)}" for x in gap)


def row(name, measure, today, new, gap, keep):
    cells = [name, measure, today, new, points(gap), "kept" if keep else "removed"]
    return "| " + " | ".join(map(str, cells)) + " |"


def agent_row(old, new):
    if not (old and new):
        return f"| {AGENT} | right answers | {NOT_RUN} | {NOT_RUN} | {NOT_RUN} | {NOT_RUN} |"
    v = verdict(old, new)
    was, now = (f"{v[w]['right']} of {v[w]['questions']}" for w in ("checked", "agent"))
    return row(AGENT, "right answers", was, now, v["gap"]["gap_range"], v["keep"])


def agent_text(old, new):
    """The agent loop against today's way, each part of the rule, for docs/fixes.md."""
    if not (old and new):
        return f"Result: {NOT_RUN}."
    v = verdict(old, new)
    was, now, gap = v["checked"], v["agent"], v["gap"]
    missed = ", ".join(part for part, met in v["rule"].items() if not met)
    return (
        f"Result: right answers {was['right']} to {now['right']} of {was['questions']} "
        f"({points(gap['gap_range'])} points); won {', '.join(gap['won']) or 'none'}; lost "
        f"{', '.join(gap['lost']) or 'none'}; confident and wrong {was['confident_and_wrong']} to "
        f"{now['confident_and_wrong']}; median seconds {was['median_seconds']} to "
        f"{now['median_seconds']}; searches {was['searches']} to {now['searches']}; cut-off replies "
        f"{now['cut_off_replies']}. By the rule: "
        + ("kept." if v["keep"] else f"removed (not met: {missed}).")
    )


def stop_text(old, new):
    """The answers with the stop for a repeated line against those before it."""
    if not (old and new):
        return f"Answers with the stop: {NOT_RUN}."
    parts = []
    for name, test in (("right answers", right), ("confident and wrong", sure_and_wrong)):
        # In the order of the ids, so each place is the same question in both files.
        was, now = (
            [int(test(r)) for r in sorted(f["rows"], key=lambda r: r["id"])] for f in (old, new)
        )
        gap = points(bootstrap_gap(now, was))
        parts.append(f"{name} {sum(was)}/{len(was)} to {sum(now)}/{len(now)} ({gap} points)")
    worse = worse_than(old["rows"], new["rows"], load("../gate.json")["most_lost_in_a_group"])
    found = "; ".join(worse) or "the score gate finds nothing worse"
    return f"Answers with the stop: {', '.join(parts)}; {found}."


def agent_files():
    return [judged(f"phase-10-answers-{way}.json") for way in ("checked", "agent")]


def stop_files():
    names = ("phase-7-answers-search.json", "phase-7-answers-search-no-repeat.json")
    return [judged(name) for name in names]
