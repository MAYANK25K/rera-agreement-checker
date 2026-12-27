"""Scores the agreement check on the made agreements against their answer key.

Run by hand: uv run python -m evals.check_agreements. It needs no model and no database. The worst
mistake, "matches" for a clause that differs or is missing, is counted alone with every case.
The public agreements are not in Git, so they are scored only when their PDFs are on this machine.
"""

import json
from datetime import datetime

from app.check import check_agreement
from evals.check_labels import read_rows
from evals.run import EVALS, git

FOLDER = EVALS / "agreements"


def score_rows(labels, results):
    """Put the label of the key next to our label. `results` is {agreement: {clause: result}}."""
    rows = []
    for label in labels:
        ours = results[label["agreement"]][label["clause"]]
        row = {"agreement": label["agreement"], "clause": label["clause"]}
        row |= {"expected": label["label"], "label": ours["label"], "sure": label["sure"]}
        rows.append(row | {k: ours[k] for k in ("reason", "quote", "page", "doc", "rule_page")})
    return rows


def is_worst(row):
    return row["label"] == "matches" and row["expected"] in {"differs", "missing"}


def count_right(rows):
    return f"{sum(row['label'] == row['expected'] for row in rows)}/{len(rows)}"


def totals(rows):
    rows = [row for row in rows if row["sure"] == "yes"]
    clauses, expected = dict.fromkeys(r["clause"] for r in rows), {r["expected"] for r in rows}
    return {
        "right": count_right(rows),
        "right_by_clause": {c: count_right([r for r in rows if r["clause"] == c]) for c in clauses},
        "right_by_expected": {
            e: count_right([r for r in rows if r["expected"] == e]) for e in sorted(expected)
        },
        "not_sure": sum(row["label"] == "not sure" for row in rows),
        "worst_mistakes": sum(is_worst(row) for row in rows),
        "worst_mistake_cases": [row for row in rows if is_worst(row)],
    }


def check_set(folder, labels):
    """Check every agreement of a key whose PDF is here. Return the scores and the names left out."""
    names = dict.fromkeys(label["agreement"] for label in labels)
    files = {name: folder / f"{name}.pdf" for name in names}
    results = {
        name: {row["clause"]: row for row in check_agreement(file)}
        for name, file in files.items()
        if file.exists()
    }
    rows = score_rows([label for label in labels if label["agreement"] in results], results)
    skipped = [name for name in names if name not in results]
    return {"totals": totals(rows) if rows else None, "skipped": skipped, "rows": rows}


def main():
    result = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": None,
        "made": check_set(FOLDER / "made", read_rows(FOLDER / "made.csv")),
        "public": check_set(FOLDER / "docs", read_rows(FOLDER / "public_labels.csv")),
    }
    path = EVALS / "results" / "phase-9-code-only.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name in ("made", "public"):
        print(
            name, json.dumps(result[name]["totals"], indent=1), "skipped:", result[name]["skipped"]
        )


if __name__ == "__main__":
    main()
