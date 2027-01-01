"""Writes the numbers of our result files into the README, docs/scores.md and docs/fixes.md.

Run by hand after a label or result file changes: uv run python -m evals.fill_readme. It counts
the rows in those files, so nobody types a number and the documents cannot drift away from the data.
"""

import re
from collections import Counter
from pathlib import Path

from evals import phase_10_runs as runs
from evals.check_labels import read_rows
from evals.phase_2_tables import SCORES_END, SCORES_START, score_numbers
from evals.phase_3_tables import READ_END, READ_START, phase_3_numbers
from evals.phase_4_tables import P4_END, P4_START, phase_4_numbers
from evals.phase_5_tables import P5_END, P5_START, phase_5_numbers
from evals.phase_6_tables import P6_END, P6_START, phase_6_numbers
from evals.phase_7_tables import P7_END, P7_START, phase_7_numbers
from evals.phase_8_tables import P8_END, P8_START, phase_8_numbers
from evals.phase_9_tables import P9_END, P9_START, phase_9_numbers
from evals.phase_10_tables import P10_END, P10_START, phase_10_numbers
from evals.phase_11_tables import P11_END, P11_START, phase_11_numbers
from evals.readme_tables import TOP_END, TOP_START, top_numbers

EVALS = Path(__file__).parent
README = EVALS.parent / "README.md"
SCORES = EVALS.parent / "docs" / "scores.md"
FIXES = EVALS.parent / "docs" / "fixes.md"
RESULTS = EVALS / "results"
START, END = "<!-- label numbers: start -->", "<!-- label numbers: end -->"
CHECK_START, CHECK_END = "<!-- label check: start -->", "<!-- label check: end -->"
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
    return "\n".join([*lines, "", label_check()])


def label_check():
    checks = read_rows(EVALS / "results" / "label_check.csv")
    first = [row["agree"] for row in checks if row["sample"] == "first 30"]
    extra = [row["agree"] for row in checks if row["sample"] == "extra 5"]
    return (
        f"I checked a random sample of {len(first)} labels by hand and agreed with {first.count('yes')}. "
        f"Of {len(extra)} more from two kinds that came later, I agreed with {extra.count('yes')}."
    )


def replace(text, start, end, body):
    new = f"{start}\n{body}\n{end}"
    return re.sub(f"{start}.*?{end}", lambda _: new, text, flags=re.DOTALL)


def fill_top(text):
    """The README holds only the short tables. The long ones are in docs/scores.md."""
    text = replace(text, TOP_START, TOP_END, top_numbers())
    return replace(text, CHECK_START, CHECK_END, label_check())


def fill(text):
    """The long tables of each phase, for docs/scores.md."""
    text = replace(text, START, END, label_numbers())
    text = replace(text, SCORES_START, SCORES_END, score_numbers())
    text = replace(text, READ_START, READ_END, phase_3_numbers())
    text = replace(text, P4_START, P4_END, phase_4_numbers())
    text = replace(text, P5_START, P5_END, phase_5_numbers())
    text = replace(text, P6_START, P6_END, phase_6_numbers())
    text = replace(text, P7_START, P7_END, phase_7_numbers())
    text = replace(text, P8_START, P8_END, phase_8_numbers())
    text = replace(text, P9_START, P9_END, phase_9_numbers())
    text = replace(text, P10_START, P10_END, phase_10_numbers())
    return replace(text, P11_START, P11_END, phase_11_numbers())


def fill_fixes(text):
    """The two phase 10 results in docs/fixes.md that wait for a run of the model."""
    text = replace(text, runs.STOP_START, runs.STOP_END, runs.stop_text(*runs.stop_files()))
    return replace(text, runs.AGENT_START, runs.AGENT_END, runs.agent_text(*runs.agent_files()))


if __name__ == "__main__":
    for path, new in ((README, fill_top), (SCORES, fill), (FIXES, fill_fixes)):
        path.write_text(new(path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
