"""The second gate: GitHub stops a pull request that makes the check of agreements worse.

Run by hand: uv run python -m evals.agreement_gate. It checks the made agreements by code, with no
model, and compares with the saved scores. It fails when fewer labels are right or more changed
clauses are called fine. The public agreements are left out, because their PDFs are not in Git. After
a better run, save it with evals.check_agreements and put its name into SAVED.
"""

from evals.check_agreements import FOLDER, check_set, is_worst
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json

SAVED = "phase-11-agreements-drawn-final.json"


def is_right(row):
    return row["label"] == row["expected"]


def names(rows, test):
    """The clauses that a test is true for. Clauses with an unsure key do not count in the scores."""
    return {f"{r['agreement']} {r['clause']}" for r in rows if r["sure"] == "yes" and test(r)}


def compare(saved, fresh):
    keys = [
        {(r["agreement"], r["clause"], r["expected"], r["sure"]) for r in rows}
        for rows in (saved, fresh)
    ]
    if keys[0] != keys[1]:
        return ["the saved file and this run have other clauses"]
    found = []
    right, now = names(saved, is_right), names(fresh, is_right)
    if len(now) < len(right):
        lost = ", ".join(sorted(right - now))
        found.append(f"right labels fell from {len(right)} to {len(now)}: {lost}")
    worst, now = names(saved, is_worst), names(fresh, is_worst)
    if len(now) > len(worst):
        new = ", ".join(sorted(now - worst))
        found.append(f"worst mistakes rose from {len(worst)} to {len(now)}: {new}")
    return found


def problems():
    fresh = check_set(FOLDER / "made", read_rows(FOLDER / "made.csv"))
    return compare(read_json(RESULTS / SAVED)["made"]["rows"], fresh["rows"])


def main():
    found = problems()
    print("\n".join(found) or "the gate of the agreement check passed")
    raise SystemExit(1 if found else 0)


if __name__ == "__main__":
    main()
