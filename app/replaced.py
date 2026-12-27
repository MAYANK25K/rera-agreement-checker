"""Old, wrong and outranked words, and the NOTE line that goes in front of a piece holding them.

data/replaced.csv lists them by hand, each with the words that count instead. app/answer.py prints
the note between the head line and the text of a piece. The note is made when the prompt is built
and never stored in the piece, so vectors, BM25 and the reranker see the same text as before.
"""

import csv
import re
from pathlib import Path

ROWS_FILE = Path(__file__).parent.parent / "data" / "replaced.csv"
WORDS = {"replaced": "OLD WORDS", "wrong": "WRONG TODAY", "outranked": "DOES NOT DECIDE"}


def squeeze(text):
    """Drop spaces and use one kind of quote mark and dash, because the PDFs mix them."""
    text = re.sub(r"[“”„]", '"', re.sub(r"[‘’`]", "'", text))
    return re.sub(r"\s", "", re.sub(r"[‐‑–—]", "-", text))


def load_rows(file=ROWS_FILE):
    # The app reads the file itself, so it never imports from evals.
    with Path(file).open(encoding="utf-8", newline="") as text:
        return list(csv.DictReader(text))


def old_note(row):
    """One line: the old words, the day the change counts from, and the words that count instead."""
    since = f" from {row['since']}" if row["since"] else ""
    better = row["better"]
    if row["better_quote"]:
        better += f': "{row["better_quote"]}"'
    return f'NOTE, {WORDS[row["kind"]]}: "{row["quote"]}" Instead{since}, {better}'


def notes_for(doc, text, rows):
    """The notes of one piece: one line for each old rule whose words stand in it."""
    text = squeeze(text)
    found = [row for row in rows if row["doc"] == doc and squeeze(row["quote"]) in text]
    return "\n".join(old_note(row) for row in found)


def with_notes(pieces, rows=None):
    """Copies of the pieces. A piece that holds old words gets a "note"; the others get nothing."""
    rows = load_rows() if rows is None else rows
    marked = []
    for piece in pieces:
        note = notes_for(piece["doc"], piece["text"], rows)
        marked.append(piece | {"note": note} if note else dict(piece))
    return marked
