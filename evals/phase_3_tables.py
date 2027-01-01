"""Writes the phase 3 tables for the README: PDF readers and ways to cut, from the saved results.

evals/fill_readme.py calls it. It is a separate file so that one stays under 150 lines.
Every number comes from evals/results/phase-3-readers.json and phase-3-cuts.json.
"""

import json
from pathlib import Path

from evals.metrics import bootstrap_gap

RESULTS = Path(__file__).parent / "results"
READ_START, READ_END = "<!-- phase 3: start -->", "<!-- phase 3: end -->"
CUTS = {
    "fixed": "Fixed: 1,000 letters per page (starting point B)",
    "fixed-clean": "Fixed, after removing page headers",
    "heading": "At headings",
    "clause": "At clause numbers (kept)",
    "child": "Small pieces for search, full clause for the model",
    "clause+context": "At clause numbers, with a context line",
    "child+context": "Small pieces, with a context line",
    "clause-1500": "At clause numbers, at most 1,500 letters",
    "clause-3000": "At clause numbers, at most 3,000 letters",
}
# The comparisons that decide what is kept. Each pair is "new way", "old way".
PAIRS = [("clause", "fixed"), ("fixed-clean", "fixed"), ("clause+context", "clause")]


def readers_table():
    table = json.loads((RESULTS / "phase-3-readers.json").read_text(encoding="utf-8"))
    lines = [
        (
            "| Reader | Label quotes found | Same words as the written-down scans | Marathi phrases "
            "| Header and footer lines left | Median seconds per page |"
        ),
        "|---|---|---|---|---|---|",
    ]
    for name, result in table.items():
        t = result["totals"]
        lines.append(
            f"| {name} | {t['quotes_found']} | {t['mean_same_as_typed']} "
            f"| {t['marathi_phrases_found']} | {t['noise_lines_left']} "
            f"| {t['median_seconds_per_page']} |"
        )
    return lines


def cuts_table(methods, budgets):
    lines = [
        "| Way to cut | Pieces | Median tokens per piece | Quotes whole in one piece "
        + "".join(f"| Reached at {b:,} tokens " for b in budgets)
        + "|",
        "|---|---|---|---|" + "---|" * len(budgets),
    ]
    for key, title in CUTS.items():
        m = methods[key]
        reached = "".join(f"| {m[f'reached_{b}']} " for b in budgets)
        lines.append(
            f"| {title} | {m['pieces_searched']} | {m['median_tokens_per_sent_piece']:g} "
            f"| {m['quotes_whole_in_one_piece']} {reached}|"
        )
    return lines


def luck_lines(methods, budgets):
    def reached(key, budget):
        return [int(r["reached"][str(budget)]) for r in methods[key]["rows"]]

    lines = []
    for new, old in PAIRS:
        for b in budgets:
            low, high = bootstrap_gap(reached(new, b), reached(old, b))
            gap = sum(reached(new, b)) - sum(reached(old, b))
            verdict = "not proven" if low <= 0 <= high else "more than luck"
            lines.append(
                f"- {CUTS[new]} against {CUTS[old].split(' (')[0].lower()}, {b:,} tokens: "
                f"{gap:+d} questions, likely range {low * 100:.1f} to {high * 100:.1f} points, {verdict}."
            )
    return lines


def phase_3_numbers():
    saved = json.loads((RESULTS / "phase-3-cuts.json").read_text(encoding="utf-8"))
    methods, budgets = saved["methods"], saved["budgets"]
    lines = readers_table() + [""] + cuts_table(methods, budgets) + [""]
    return "\n".join(lines + luck_lines(methods, budgets))
