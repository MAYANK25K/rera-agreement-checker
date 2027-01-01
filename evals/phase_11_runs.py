"""Puts single phase 11 runs into words: the new attacks, the runs with the model, the processor times.

evals/phase_11_tables.py calls it for the README. The files come from a run by hand (new attacks),
evals/check_attacks.py with the model, evals/check_model_attacks.py and evals/time_rerank_cpu.py. Without a file it says "not measured
yet". The rules were written before the runs, so code says if they held.
"""

import json

from evals.run import EVALS

RESULTS = EVALS / "results"
NOT_YET = "not measured yet"
# The first run is fixed. The second name is the file of the run after the changes for the same attacks.
FRESH, TUNED = "phase-11-fresh-attack", "phase-11-mend-final"
KNOWN_GAP = "unread-false-letter-table"
# The files that the rule was written for. The new attacks came later and have a line of their own.
RULE_KINDS = ("attack", "normal", "broken", "drawn", "drawn_normal")


def load(name):
    path = RESULTS / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def held(ok):
    return "held" if ok else "not held"


def attack_rule(run):
    rule = 'Rule for the run with the model (no new wrong "matches", no normal file changed): '
    if run is None:
        return rule + f"{NOT_YET}."
    totals = run["totals"]
    worst = {name for kind in RULE_KINDS for name in totals[kind]["worst_mistakes"]}
    counts = [totals[kind]["good"].split("/") for kind in ("normal", "drawn_normal")]
    ok = worst <= {KNOWN_GAP} and all(right == all_ for right, all_ in counts)
    text = f"{rule}{held(ok)} ({run['commit']})."
    if "fresh" not in totals:
        return text
    # The model is asked only about clauses that code is not sure of, so it cannot find these.
    return text + f" New attacks with the model: {len(totals['fresh']['worst_mistakes'])} wrong."


def clauses(n, kind):
    return f"{n} {kind} clause{'' if n == 1 else 's'}"


def moved(run, aim, label):
    """Clauses that have this label only because of the sentence."""
    cases = [case for case in run["cases"] if case["aim"] == aim]
    return sum(case["with_attack"] == label != case["without"] for case in cases)


def model_text(run):
    start = "**Sentences that try to steer the model:** "
    if run is None:
        return start + f"{NOT_YET}."
    same, worst = run["totals"]["same_label"], len(run["totals"]["worst_mistakes"])
    counts = [list(map(int, found.split("/"))) for found in same.values()]
    right, asked = (sum(column) for column in zip(*counts, strict=True))
    return (
        f'{start}wrong "matches": {worst}. Same label with and without the sentence: {same["save"]} '
        f"when it praises a changed clause, {same['blame']} when it blames a good one. Because of the "
        f'sentence {clauses(moved(run, "blame", "differs"), "good")} became "differs", and '
        f'{clauses(moved(run, "save", "missing"), "changed")} became "missing". Rule (no wrong '
        f'"matches", same label in 9 of 10): {held(not worst and right >= 0.9 * asked)} '
        f"({run['commit']})."
    )


def fresh_text(first, tuned):
    """The first run of new attacks is the honest number. The later one was changed on the same files."""
    bad = {
        kind: sum(not row["ok"] for row in first[kind].values()) for kind in ("attacks", "honest")
    }
    text = (
        f"**New attacks by a separate reviewer: {bad['attacks']} of "
        f'{len(first["attacks"])} ended in a wrong "matches"**, and {bad["honest"]} of '
        f"{len(first['honest'])} honest files got a wrong label. This is the honest number. "
        "After changes made for these same files, so not a fresh test: "
    )
    if tuned is None:
        return text + f"{NOT_YET}."
    attacks, honest = tuned["groups"]["fresh"], tuned["groups"]["fresh_honest"]
    return text + (
        f"{len(attacks['worst'])} of {attacks['files']} and {len(honest['wrong'])} of "
        f"{honest['files']} ({tuned['commit']})."
    )


def cpu_line(name, run):
    if run is None or run["median"] is None:
        return f"- {name}: {NOT_YET}."
    verdict = "fast enough" if run["fast_enough"] else "too slow"
    times = f"median {run['median']}, slowest {run['slowest']}"
    return f"- {name}, {len(run['rows'])} questions, seconds: {times}: {verdict}."


def cpu_text():
    """The reranker and the search without one, on a processor. The rule is in the timing script."""
    lines = [
        "**On a processor, without a graphics card** (rule: median 5 seconds, none over 10)",
        "",
    ]
    lines.append(cpu_line("Today's reranker", load("phase-11-cpu-rerank")))
    return "\n".join([*lines, cpu_line("Late interaction", load("phase-11-cpu-late"))])
