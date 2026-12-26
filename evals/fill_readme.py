"""Writes the numbers about our labels and our starting points into the README.

Run by hand after a label or result file changes: uv run python -m evals.fill_readme. It counts
the rows in those files, so nobody types a number and the README cannot drift away from the data.
"""

import json
import re
from collections import Counter
from pathlib import Path

from evals.check_labels import read_rows
from evals.metrics import bootstrap_gap
from evals.phase_3_tables import READ_END, READ_START, phase_3_numbers
from evals.phase_4_tables import P4_END, P4_START, phase_4_numbers

EVALS = Path(__file__).parent
README = EVALS.parent / "README.md"
RESULTS = EVALS / "results"
START, END = "<!-- label numbers: start -->", "<!-- label numbers: end -->"
SCORES_START, SCORES_END = "<!-- starting points: start -->", "<!-- starting points: end -->"
AGREEMENTS = {
    "made": "Agreements that we changed ourselves",
    "public_labels": "Public blank agreements",
    "deviation_labels": "Lists of builders about their own changes",
}


def label_numbers():
    questions = Counter(row["group"] for row in read_rows(EVALS / "questions.csv"))
    lines = [
        f"{questions.total()} questions: " + ", ".join(f"{n} {g}" for g, n in questions.items())
    ]
    lines += [
        "",
        "| Clause labels | Files | Matches | Differs | Missing | Not sure |",
        "|---|---|---|---|---|---|",
    ]
    for name, title in AGREEMENTS.items():
        rows = read_rows(EVALS / "agreements" / f"{name}.csv")
        labels = Counter(row["label"] for row in rows)
        counts = [labels[label] for label in ("matches", "differs", "missing", "not sure")]
        files = len({row["agreement"] for row in rows})
        lines.append(f"| {title} | {files} | " + " | ".join(map(str, counts)) + " |")
    checks = read_rows(EVALS / "results" / "label_check.csv")
    first = [row["agree"] for row in checks if row["sample"] == "first 30"]
    extra = [row["agree"] for row in checks if row["sample"] == "extra 5"]
    lines.append(
        f"\nI checked a random sample of {len(first)} labels by hand and agreed with {first.count('yes')}. "
        f"Of {len(extra)} more from two kinds that came later, I agreed with {extra.count('yes')}."
    )
    return "\n".join(lines)


def score_table(a, b):
    """One row per score, one column per starting point."""
    names = [
        ("right", "Right answers (judge, then code)"),
        ("refused_outside_documents", "Said 'I did not find this' when the answer is not there"),
        ("refused_inside_documents", "Said 'I did not find this' when the answer is there"),
        ("median_seconds", "Median seconds per question"),
        ("slowest_5_percent_seconds", "Slowest 5 in 100, seconds"),
        ("mean_prompt_tokens", "Mean prompt tokens"),
        ("recall_at_5", "Recall@5: mean share of the right pieces in the top 5"),
        ("hit_at_5", "Questions with at least one right piece in the top 5"),
        ("mrr", "MRR (search only)"),
    ]
    lines = ["| Score | A: no search | B: simple search |", "|---|---|---|"]
    lines += [f"| {title} | {a.get(k, '-')} | {b.get(k, '-')} |" for k, title in names]
    lines += ["", "| Group | A | B |", "|---|---|---|"]
    lines += [f"| {g} | {n} | {b['right_by_group'][g]} |" for g, n in a["right_by_group"].items()]
    return lines


def luck_line(a_rows, b_rows):
    """Says whether the gap in right answers is more than resampling luck."""
    # Sorted by id, so place n is the same question on both sides.
    right = [
        [int(r["verdict"]["pass"]) for r in sorted(rows, key=by_id)] for rows in (a_rows, b_rows)
    ]
    low, high = bootstrap_gap(*right)
    gap = sum(right[0]) - sum(right[1])
    verdict = "so the gap is not proven" if low <= 0 <= high else "so the gap is more than luck"
    return (
        f"A has {gap} more right answers than B. The likely range from resampling the questions "
        f"is {low * 100:.1f} to {high * 100:.1f} points, {verdict}."
    )


def hit_at_5(rows):
    """How many searched questions got at least one right piece back. Easier to read than Recall@5."""
    scored = [r for r in rows if r.get("right")]
    return f"{sum(bool(set(r['found']) & set(r['right'])) for r in scored)}/{len(scored)}"


def score_numbers():
    a, b = (json.loads((RESULTS / f"phase-2-{s}.json").read_text(encoding="utf-8")) for s in "ab")
    b["totals"]["hit_at_5"] = hit_at_5(b["rows"])
    lines = score_table(a["totals"], b["totals"])
    lines += ["", luck_line(a["rows"], b["rows"]), ""]
    read = read_rows(RESULTS / "phase-2-failures.csv")
    for start in "ab":
        causes = Counter(row["cause"] for row in read if row["start"] == start)
        found = ", ".join(f"{n} {cause}" for cause, n in causes.most_common())
        lines.append(
            f"Causes in {causes.total()} failures of {start.upper()} that we read: {found}."
        )
    return "\n".join(lines)


def by_id(row):
    return row["id"]


def replace(text, start, end, body):
    new = f"{start}\n{body}\n{end}"
    return re.sub(f"{start}.*?{end}", lambda _: new, text, flags=re.DOTALL)


def fill(text):
    text = replace(text, START, END, label_numbers())
    text = replace(text, SCORES_START, SCORES_END, score_numbers())
    text = replace(text, READ_START, READ_END, phase_3_numbers())
    return replace(text, P4_START, P4_END, phase_4_numbers())


if __name__ == "__main__":
    README.write_text(fill(README.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
