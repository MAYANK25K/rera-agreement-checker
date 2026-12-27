"""Writes the starting-point tables for the README: A, B and C side by side, with luck checks.

evals/fill_readme.py calls it. Every number comes from evals/results/phase-2-a.json, phase-2-b.json,
phase-4-c.json and phase-2-failures.csv, so nobody types one by hand.
"""

import json
from collections import Counter
from pathlib import Path

from evals.check_labels import read_rows
from evals.metrics import bootstrap_gap

RESULTS = Path(__file__).parent / "results"
SCORES_START, SCORES_END = "<!-- starting points: start -->", "<!-- starting points: end -->"
NAMES = [
    ("right", "Right answers (judge, then code)"),
    ("refused_outside_documents", "Said 'I did not find this' when the answer is not there"),
    ("refused_inside_documents", "Said 'I did not find this' when the answer is there"),
    ("median_seconds", "Median seconds per question"),
    ("slowest_5_percent_seconds", "Slowest 5 in 100, seconds"),
    ("mean_prompt_tokens", "Mean prompt tokens"),
    ("gated", "Questions stopped by the 'not found' limit, with no model call"),
    ("quote_reached", "Whole label quote in the text sent to the model"),
    ("recall_at_5", "Recall@5: mean share of the right pieces in the top 5"),
    ("hit_at_5", "Questions with at least one right piece in the top 5"),
    ("mrr", "MRR (search only)"),
]


def score_table(a, b, c):
    """One row per score, one column per starting point."""
    lines = ["| Score | A: no search | B: simple search | C: clause pieces and limit |"]
    lines += ["|---|---|---|---|"]
    for key, title in NAMES:
        lines.append(f"| {title} | " + " | ".join(str(x.get(key, "-")) for x in (a, b, c)) + " |")
    lines += ["", "| Group | A | B | C |", "|---|---|---|---|"]
    for group, n in a["right_by_group"].items():
        lines.append(
            f"| {group} | {n} | {b['right_by_group'][group]} | {c['right_by_group'][group]} |"
        )
    return lines


def luck_line(first, second, rows_first, rows_second):
    """Says whether the gap in right answers is more than resampling luck."""
    # Sorted by id, so place n is the same question on both sides.
    right = [
        [int(r["verdict"]["pass"]) for r in sorted(rows, key=lambda r: r["id"])]
        for rows in (rows_first, rows_second)
    ]
    low, high = bootstrap_gap(*right)
    gap = sum(right[0]) - sum(right[1])
    verdict = "so the gap is not proven" if low <= 0 <= high else "so the gap is more than luck"
    return (
        f"{first} has {gap:+d} right answers against {second}. The likely range from resampling "
        f"the questions is {low * 100:.1f} to {high * 100:.1f} points, {verdict}."
    )


def hit_at_5(rows):
    """How many searched questions got at least one right piece back. Easier to read than Recall@5."""
    scored = [r for r in rows if r.get("right")]
    return f"{sum(bool(set(r['found']) & set(r['right'])) for r in scored)}/{len(scored)}"


def limit_line(c_rows, b_rows):
    """What the 'not found' limit did. B is the same search without the limit, with other pieces."""
    b_pass = {r["id"]: bool(r["verdict"]["pass"]) for r in b_rows}
    stopped = [r for r in c_rows if r["gated"]]
    inside = [r for r in stopped if r["group"] != "not in the documents"]
    c_right = sum(bool(r["verdict"]["pass"]) for r in inside)
    b_right = sum(b_pass[r["id"]] for r in inside)
    return (
        f"The limit stopped {len(stopped)} questions: {len(stopped) - len(inside)} that the documents "
        f"cannot answer (B refused those anyway) and {len(inside)} that they can answer. Of those "
        f"{len(inside)}, C has {c_right} right and B has {b_right}. Phase 5 ran C without the limit "
        "(see the table in the phase 5 section), and the limit was removed."
    )


def score_numbers():
    a, b, c = (
        json.loads((RESULTS / name).read_text(encoding="utf-8"))
        for name in ("phase-2-a.json", "phase-2-b.json", "phase-4-c.json")
    )
    b["totals"]["hit_at_5"] = hit_at_5(b["rows"])
    lines = score_table(a["totals"], b["totals"], c["totals"]) + [""]
    lines += [
        luck_line("A", "B", a["rows"], b["rows"]),
        luck_line("C", "B", c["rows"], b["rows"]),
        luck_line("C", "A", c["rows"], a["rows"]),
        "",
        limit_line(c["rows"], b["rows"]),
        "",
    ]
    read = read_rows(RESULTS / "phase-2-failures.csv")
    for start in "ab":
        causes = Counter(row["cause"] for row in read if row["start"] == start)
        found = ", ".join(f"{n} {cause}" for cause, n in causes.most_common())
        lines.append(
            f"Causes in {causes.total()} failures of {start.upper()} that we read: {found}."
        )
    return "\n".join(lines)
