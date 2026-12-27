"""Checks by code whether a quote really stands in the clause it names.

app/checked.py calls it for every quote of an answer, and evals/ calls it for old answers. The same
words in the same order pass. Line breaks, spaces, capital letters and the kind of quote mark do not
count, because the PDF texts mix them. A changed word, number or comma does not pass.
"""

import re

from app.replaced import notes_for

# Letters without spaces. "within thirty days" stands in many clauses and proves nothing.
# The labels use the same 20 (evals/check_labels.py).
SHORTEST_QUOTE = 20
# Each part of a quote shortened with "..." needs this many, or a lone "not" could be put anywhere.
SHORTEST_PART = 10
TOO_SHORT = "too short to prove anything"
NOT_THERE = "not word for word in this clause"
CUT = re.compile(r"\[?(?:\.{3,}|…)\]?")
SAME = str.maketrans(dict.fromkeys('“”„‘’`"', "'") | dict.fromkeys("‐‑–—", "-") | {"*": None})


def plain(text):
    """One kind of quote mark and dash, small letters, and no stars (the model uses them for bold)."""
    return text.translate(SAME).casefold()


def quote_parts(quote):
    """The parts between "...", without spaces and without marks at the ends. A part without any
    letter or number is dropped: the model forms print blanks as dots, like "Rs....../-(......)"."""
    parts = [re.sub(r"\s", "", part).strip(".,;:'") for part in CUT.split(plain(quote))]
    return [part for part in parts if any(letter.isalnum() for letter in part)]


def pattern(part):
    """The letters of the part with any spaces between them. The ends must be ends of a word or
    number, so "able to" is not found in "unable to", and "5 per cent" not in "1.5 per cent"."""
    letters = r"\s*".join(re.escape(letter) for letter in part)
    start = r"(?<!\w)" if part[0].isalnum() else ""
    start += r"(?<!\d[.,])" if part[0].isdigit() else ""
    end = r"(?!\w)" if part[-1].isalnum() else ""
    end += r"(?![.,]\d)" if part[-1].isdigit() else ""
    return re.compile(start + letters + end)


def quote_problem(quote, clause):
    """Why the quote is not proven by the text of the clause, or "" when it is."""
    parts = quote_parts(quote)
    if len("".join(parts)) < SHORTEST_QUOTE or min(map(len, parts)) < SHORTEST_PART:
        return TOO_SHORT
    text, place = plain(clause), 0
    for part in parts:
        # Each part must come after the one before it, as in the clause.
        found = pattern(part).search(text, place)
        if not found:
            return NOT_THERE
        place = found.end()
    return ""


def source_of(quote, clause, rows):
    """Where the quote stands: document and page of the clause, or "" when it is not proven.
    rows are the old rules of app/replaced.py: the NOTE above a clause prints the words that count
    today, so the model may quote them, and then the source is the paper they come from."""
    if not quote_problem(quote, clause["text"]):
        last = clause.get("last_page", clause["page"])
        pages = clause["page"] if last == clause["page"] else f"{clause['page']} to {last}"
        return f"{clause['doc']}, page {pages}"
    for row in rows:
        noted = notes_for(clause["doc"], clause["text"], [row])
        if noted and not quote_problem(quote, row["better_quote"]):
            return row["better"]
    return ""
