"""Old, wrong and outranked words in the texts the answer model reads, and what counts instead.

data/replaced.csv lists them by hand. Replaced words with their new words on record are swapped
for "[replaced from DAY by SOURCE: "new words"]"; the others get a NOTE line above the text.
Both are made when the prompt is built and never stored, so search sees the same text as before.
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


def swaps(row):
    # Only replaced words with the new words on record can be swapped; the rest keep a NOTE,
    # because wrong or outranked words are still printed in a valid paper.
    return row["kind"] == "replaced" and bool(row["better_quote"])


def swap_old_words(text, row):
    """The text with the old words cut out and the new words in brackets in their place."""
    kept = [(i, squeeze(ch)) for i, ch in enumerate(text) if squeeze(ch)]
    flat, quote = "".join(ch for _, ch in kept), squeeze(row["quote"])
    start = flat.find(quote)
    if start < 0:
        return text
    first, last = kept[start][0], kept[start + len(quote) - 1][0] + 1
    since = f" from {row['since']}" if row["since"] else ""
    new = f'[replaced{since} by {row["better"]}: "{row["better_quote"]}"]'
    return text[:first] + new + text[last:]


def notes_for(doc, text, rows):
    """The notes of one piece: one line for each old rule whose words stand in it."""
    text = squeeze(text)
    found = [row for row in rows if row["doc"] == doc and squeeze(row["quote"]) in text]
    return "\n".join(old_note(row) for row in found)


def with_notes(pieces, rows=None):
    """Copies of the pieces: replaced words swapped for the new ones, a "note" for the others."""
    rows = load_rows() if rows is None else rows
    marked = []
    for piece in pieces:
        text = piece["text"]
        for row in rows:
            if row["doc"] == piece["doc"] and swaps(row):
                text = swap_old_words(text, row)
        note = notes_for(piece["doc"], text, [row for row in rows if not swaps(row)])
        marked.append(piece | {"text": text} | ({"note": note} if note else {}))
    return marked
