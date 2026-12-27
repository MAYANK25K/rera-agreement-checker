"""Finds the quotes inside a written answer, and the number of the text that each one names.

app/answer_form.py checks them before an answer goes out, and evals/ counts them in saved answers,
so both read an answer in the same way. A quote stands between two marks, like [2] "the words".
"""

import re

from app.quotes import SHORTEST_QUOTE

# A paragraph, or one quote mark inside it.
MARK = re.compile(r'\n\n|"')
NUMBER = re.compile(r"\[(\d+)\]")


def straight(text):
    return re.sub("[“”„]", '"', text)


def quote_spans(text):
    """(start, end) of each outer quote, without its marks. A mark after a space opens, any other
    closes. An answer that copies a whole NOTE line counts by the quotes inside it, because the
    NOTE is our own text and not a quote. A blank line ends a quote that was never closed."""
    spans, open_at = [], []
    for mark in MARK.finditer(text):
        at = mark.start()
        if mark[0] != '"':
            open_at = []
        elif at == 0 or text[at - 1] in " \n\t(*[":
            open_at.append(at + 1)
        elif open_at:
            start = open_at.pop()
            outer = all(text.startswith("NOTE", place) for place in open_at)
            if outer and not text.startswith("NOTE", start):
                spans.append((start, at))
    return spans


def named_clause(text, start, end):
    """The number right after the quote, else the last one before it, else the next one after it.
    Only inside the paragraph: a number further away belongs to something else."""
    after = re.match(r"[ \t.,;:)*]*\[(\d+)\]", text[end:])
    if after:
        return int(after[1])
    before = NUMBER.findall(text[:start].rpartition("\n\n")[2])
    later = NUMBER.findall(text[end:].partition("\n\n")[0])
    return int(before[-1]) if before else int(later[0]) if later else None


def cited_quotes(answer):
    """(clause number or None, quote) for each quote that is long enough to prove something."""
    text = straight(answer)
    return [
        (named_clause(text, start - 1, end + 1), text[start:end])
        for start, end in quote_spans(text)
        if len(re.sub(r"\s", "", text[start:end])) >= SHORTEST_QUOTE
    ]
