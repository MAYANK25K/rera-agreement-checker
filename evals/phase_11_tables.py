"""Writes the phase 11 part of the README: the attack files, the normal files and the agreements.

evals/fill_readme.py calls it. The files come from evals/check_attacks.py and evals/check_agreements.py.
The runs that wait for a model or a quiet processor come from evals/phase_11_runs.py.
"""

from collections import Counter

from evals import phase_11_runs as single
from evals.phase_11_runs import NOT_YET, attack_rule, cpu_text, load, model_text

P11_START, P11_END = "<!-- phase 11: start -->", "<!-- phase 11: end -->"
KINDS = {
    "attack": "Attack files, first set",
    "normal": "Normal files, first set",
    "drawn": "Attack files, from a review",
    "drawn_normal": "Normal files, from the review",
    "broken": "Broken files, refused with a clear message",
}
STEPS = {
    "attack": [
        ("before", "attacks-before"),
        ("white, tiny and outside text", "attacks-hidden-text"),
        ("page headers", "attacks-page-headers"),
        ("odd letters", "attacks-odd-letters"),
        ("Hinglish", "attacks-hinglish"),
        ("sentences that cancel", "attacks-cancel"),
    ],
    "drawn": [
        ("before", "drawn-before"),
        ("compare with the drawn page", "drawn-hidden"),
        ("words that we cannot read", "drawn-unread"),
        ("broken words, footers, cancelled numbers", "drawn-all"),
    ],
}


def cell(run, kind):
    if run is None:
        return NOT_YET
    totals = run["totals"][kind]
    return f"{totals['good']}, {len(totals['worst_mistakes'])} wrong"


def attack_rows(before, drawn_before, now, with_model):
    """The first set was run before any fix, the second set later, before the fixes for it."""
    rows = []
    for kind, title in KINDS.items():
        first = drawn_before if kind.startswith("drawn") else before
        cells = [title, *(cell(run, kind) for run in (first, now, with_model))]
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def step_line(kind):
    found = [(name, load(f"phase-11-{file}")["totals"][kind]) for name, file in STEPS[kind]]
    return f"- {KINDS[kind]}: " + "; ".join(
        f"{name} {len(totals['worst_mistakes'])}" for name, totals in found
    )


def became(run):
    """How often each label of an attack file changed, and into what."""
    rows = run["rows"]["attack"] + run["rows"]["drawn"]
    changes = Counter(change for row in rows for change in row["changed"].values())
    return ", ".join(f"{change} {n}" for change, n in changes.most_common())


def added(before, now):
    old = {row["name"] for row in before["rows"]["attack"]}
    return [row["name"] for row in now["rows"]["attack"] if row["name"] not in old]


def agreement_rows():
    """The gain of the public set came with the merge of phase 9, so the middle file is shown too."""
    runs = [load(f"phase-11-agreements-{n}") for n in ("before", "merged", "drawn-final")]
    lines = [
        '| Right labels, and how many wrong "matches" | Before | After the merge with phase 9 | Now |'
    ]
    lines.append("|---|---|---|---|")
    for kind in ("made", "public"):
        totals = [run[kind]["totals"] for run in runs]
        cells = [f"{t['right']}, {t['worst_mistakes']} wrong" for t in totals]
        lines.append(f"| {kind.capitalize()} agreements, code alone | " + " | ".join(cells) + " |")
    return lines


def phase_11_numbers():
    names = ("attacks-before", "drawn-before", "attacks-after-mends", "attacks-with-model")
    runs = before, _, now, with_model = [load(f"phase-11-{name}") for name in names]
    head = '| Files, and how many end in a wrong "matches" | Before | Now, code alone | Now, with the model |'
    fresh = single.fresh_text(load(single.FRESH), load(single.TUNED))
    lines = [fresh, "", head, "|---|---|---|---|", *attack_rows(*runs)]
    lines += [
        f"\nThe first number counts the files where every label stays. Code alone is {now['commit']}."
    ]
    lines.append(f"Added to the first set after its first run: {', '.join(added(before, now))}.")
    lines.append(f"Labels that an attack still changes now: {became(now)}.")
    left = [name for kind in STEPS for name in now["totals"][kind]["worst_mistakes"]]
    lines.append(f'Still a wrong "matches", code alone: {", ".join(left) or "none"}.')
    lines += ['\nFiles that end in a wrong "matches" after each step:\n', *map(step_line, STEPS)]
    lines += ["", *agreement_rows(), f"\n{attack_rule(with_model)}"]
    lines += [f"\n{model_text(load('phase-11-model-attacks'))}", f"\n{cpu_text()}"]
    return "\n".join(lines)
