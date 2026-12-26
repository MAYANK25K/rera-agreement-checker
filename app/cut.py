"""Cuts the page text of a document into pieces for search, in four ways.

app/db.py stores clause pieces, evals/compare_cuts.py compares all four, evals/run.py keeps fixed
pieces for starting point B. fixed: 1,000 letters per page. heading and clause: a new piece at
each heading or clause number. child: small pieces for search that point to their full clause.
"""

import re

from app.read_pdf import clean

SIZE = 1000
# Heading and clause pieces stop growing here, so one long rule cannot fill the whole prompt.
MOST = 2000
SMALL = 400
# "17." "7.1" "15A." "(2)" at the start of a line. Letters such as (a) or (i) are items inside
# a rule: cutting there would separate "within 45 days" from what it is about.
# A bare number needs its dot, or "2016 (the Act)" at the start of a line would count.
CLAUSE = re.compile(r"^(\d+[A-Z]?\.(?:\d+\.?)*|\(\d+[A-Z]?\))\s")
SECTION = re.compile(r"^(\d+[A-Z]?(?:\.\d+)*)\.?\s*(\(\d+[A-Z]?\))?")


def fixed_pieces(doc, pages, size=SIZE):
    """Cut each page into pieces of `size` letters. A piece never runs over two pages,
    so each one keeps a page number for its quote."""
    pieces = []
    for page, text in pages.items():
        for start in range(0, len(text), size):
            pieces.append({"doc": doc, "page": page, "text": text[start : start + size]})
    return pieces


def is_clause(line):
    return bool(CLAUSE.match(line.strip()))


def is_heading(line):
    """Short, starts with a capital, no end mark: CHAPTER III, FIRST SCHEDULE, Annexure '1'."""
    line = line.strip()
    return 3 <= len(line) <= 60 and line[0].isupper() and line[-1] not in ".,;:?-—"


def piece_starts(lines, is_start, most=MOST):
    """Places in `lines` where a new piece begins: where is_start says so, and after a piece
    has grown past `most` letters."""
    starts, size = [0], 0
    for n, line in enumerate(lines):
        if n > 0 and (is_start(line) or size >= most):
            starts.append(n)
            size = 0
        size += len(line) + 1
    return starts


def clause_name(line, section):
    """Return the clause number of a first line and the section it belongs to: "(2)" after
    "17. (1)" is 17(2)."""
    line = line.strip()
    if not is_clause(line):
        return "", section
    if line.startswith("("):
        return section + CLAUSE.match(line).group(1), section
    number, sub = SECTION.match(line).groups()
    return number + (sub or ""), number


def structured_pieces(doc, pages, is_start, most=MOST):
    """Join all pages of a document, so a clause can run over a page end, then cut."""
    lines = [(n, line) for n, text in clean(pages).items() for line in text.splitlines()]
    lines = [(n, line) for n, line in lines if line.strip()]
    starts = piece_starts([line for _, line in lines], is_start, most)
    pieces, section = [], ""
    for start, end in zip(starts, starts[1:] + [len(lines)], strict=True):
        part = lines[start:end]
        name, section = clause_name(part[0][1], section)
        text = "\n".join(line for _, line in part)
        pieces.append({"doc": doc, "page": part[0][0], "last_page": part[-1][0], "text": text})
        pieces[-1]["clause"] = name
    return pieces


def heading_pieces(doc, pages):
    return structured_pieces(doc, pages, is_heading)


def clause_pieces(doc, pages):
    return structured_pieces(doc, pages, is_clause)


def child_pieces(parents, most=SMALL):
    """Small pieces for search. Each one keeps the place of its full clause in `parent`."""
    children = []
    for place, parent in enumerate(parents):
        lines = parent["text"].splitlines()
        starts = piece_starts(lines, lambda line: False, most)
        for start, end in zip(starts, starts[1:] + [len(lines)], strict=True):
            text = "\n".join(lines[start:end])
            children.append(parent | {"text": text, "parent": place})
    return children


def with_context(piece, title):
    """One line in front of a piece, so "within 45 days" says which document and clause it is."""
    clause = f", {piece['clause']}" if piece.get("clause") else ""
    return f"{title}{clause}, page {piece['page']}.\n{piece['text']}"
