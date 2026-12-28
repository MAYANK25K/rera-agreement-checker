"""Makes the list of thumbs down for the owner. Only a checked one may become a test case.

Run by hand: uv run python -m evals.check_feedback. It writes votes with a thumbs down into a second
file beside the votes, with two empty columns: "real" (yes or no) and "note". Marks that are already
there stay. For a "yes" the owner writes a new case into evals/agreements/edits.json with invented
names, because the agreement of the user was never kept.
"""

import csv

from app import feedback


def read(file):
    if not file.exists():
        return []
    with file.open(encoding="utf-8", newline="") as opened:
        return list(csv.DictReader(opened))


def to_check(votes, marked):
    """The thumbs down, each with the mark that the owner gave it before."""
    facts = feedback.COLUMNS
    marks = {tuple(r[c] for c in facts): {k: r[k] for k in ("real", "note")} for r in marked}
    empty = {"real": "", "note": ""}
    down = [vote for vote in votes if vote["vote"] == "down"]
    return [vote | marks.get(tuple(vote[c] for c in facts), empty) for vote in down]


def main():
    votes = read(feedback.FILE)
    listed = feedback.FILE.with_name(f"{feedback.FILE.stem}-to-check.csv")
    rows = to_check(votes, read(listed))
    with listed.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, [*feedback.COLUMNS, "real", "note"])
        writer.writeheader()
        writer.writerows(rows)
    real = [row for row in rows if row["real"].strip().lower() == "yes"]
    print(f"{len(votes)} votes, {len(rows)} thumbs down, {len(real)} are real. List: {listed}")
    for row in real:
        print("make a test case:", row["id"], row["clause"], row["reason"], row["note"])


if __name__ == "__main__":
    main()
