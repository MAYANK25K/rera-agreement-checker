"""Writes the numbers about our labels into the README.

Run by hand after a label file changes: uv run python -m evals.fill_readme. It counts the rows in
the label files, so nobody types a number and the README cannot drift away from the data.
"""

import re
from collections import Counter
from pathlib import Path

from evals.check_labels import read_rows

EVALS = Path(__file__).parent
README = EVALS.parent / "README.md"
START, END = "<!-- label numbers: start -->", "<!-- label numbers: end -->"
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


def fill(text):
    new = f"{START}\n{label_numbers()}\n{END}"
    return re.sub(f"{START}.*?{END}", lambda _: new, text, flags=re.DOTALL)


if __name__ == "__main__":
    README.write_text(fill(README.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
