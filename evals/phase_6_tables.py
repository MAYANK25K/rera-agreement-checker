"""Writes the phase 6 tables for the README: the failure by group, the seven ways, and the answers.

evals/fill_readme.py calls it. Every number comes from evals/results/phase-6-failures.json,
phase-6-scores.json and the judged answer files, so nobody types one by hand. The answer table
waits until the judge has marked every answer file.
"""

import json
from pathlib import Path

from evals.phase_2_tables import luck_line

RESULTS = Path(__file__).parent / "results"
P6_START, P6_END = "<!-- phase 6: start -->", "<!-- phase 6: end -->"
ANSWERS = {
    "phase-5-answers-qwen3-gpu-k8.json": "Phase 5, no old-rule help",
    "phase-6-answers-baseline.json": "NOTE above old words",
    "phase-6-answers-baseline-swap.json": "New words in place of old words",
}
# The groups the old-rule help is for; the rule to keep it was written before the run.
TARGET = ("old against new", "sources disagree")


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"totals": {}}


def failure_table(failures):
    lines = ["| Group | Questions | Whole quote in the 8 pieces | Right |", "|---|---|---|---|"]
    for group, g in failures["by_group"].items():
        reached = f"{g['reached']}/{g['with_label']}" if g["with_label"] else "-"
        lines.append(f"| {group} | {g['questions']} | {reached} | {g['right']} |")
    return lines


def way_line(name, way, baseline):
    low, high = way["gap"]
    word = "not proven" if low <= 0 <= high else "more than luck"
    cells = [f"{way['reached']} ({way['reached'] - baseline:+d})", str(way["reached_in_pool"])]
    cells += [str(len(way["won"])), str(len(way["lost"])), f"{low * 100:.1f} to {high * 100:.1f}"]
    return f"| {name} | " + " | ".join(cells) + f" | {word} |"


def ways_table(scores):
    base = scores["baseline"]
    head = (
        f"Whole quote in the first 8 pieces, of {scores['questions']} questions. "
        f"Without any way: {base['reached']} (in the 50: {base['reached_in_pool']}). With seven tries, "
        f"the best one must reach more than {scores['luck_best']} questions above that to beat luck."
    )
    lines = [
        head,
        "",
        "| Way | In the 8 | In the 50 | Won | Lost | Range, points | Gap |",
        "|---|---|---|---|---|---|---|",
    ]
    return lines + [way_line(n, w, base["reached"]) for n, w in scores["ways"].items()]


def count(text):
    return int(text.split("/")[0])


def target_right(file):
    return sum(count(file["totals"]["right_by_group"][g]) for g in TARGET)


def decision_line(phase_5, swap):
    """The rule from progress, written before the run: total at least as high, target groups higher."""
    total, total_5 = count(swap["totals"]["right"]), count(phase_5["totals"]["right"])
    keep = total >= total_5 and target_right(swap) > target_right(phase_5)
    return (
        f"- Rule set before the run: keep the new words if the total is at least {total_5} and old "
        f"against new plus sources disagree is above {target_right(phase_5)}. Result: {total} and "
        f"{target_right(swap)}, so " + ("kept." if keep else "removed.")
    )


def row_line(title, cells):
    return f"| {title} | " + " | ".join(cells) + " |"


def answer_numbers(files):
    names, loaded = [ANSWERS.get(n, n) for n in files], list(files.values())
    if not all("right" in f["totals"] for f in loaded):
        return [
            "The answer files are not all marked by the judge yet, so there is no table of right answers."
        ]
    lines = [row_line("Group", names), "|---|" + "---|" * len(names)]
    lines.append(row_line("All", [f["totals"]["right"] for f in loaded]))
    for group in loaded[0]["totals"]["right_by_group"]:
        lines.append(row_line(group, [f["totals"]["right_by_group"][group] for f in loaded]))
    lines.append("")
    for new, old in ((1, 0), (2, 0), (2, 1)):
        rows = (loaded[new]["rows"], loaded[old]["rows"])
        lines.append("- " + luck_line(names[new], names[old], *rows))
    return lines + [decision_line(loaded[0], loaded[2])]


def phase_6_numbers():
    parts = [
        failure_table(load("phase-6-failures.json")),
        ways_table(load("phase-6-scores.json")),
        answer_numbers({name: load(name) for name in ANSWERS}),
    ]
    return "\n\n".join("\n".join(part) for part in parts)
