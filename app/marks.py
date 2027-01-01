"""Finds the place of each checked clause on its page, and of the words that decide the result.

app/in_browser.py calls mark(). The online page draws the visitor's own pages and puts a marker
there. This only points at what the check found; it never changes a result.
"""

import re
from ctypes import byref, c_int

from pypdfium2 import raw

from app.deciding_words import lacks, words
from app.read_agreement import flat_page

WHOLE = 10_000  # the page is measured in hundredths of a hundredth


def pattern(some):
    """The quote has other line breaks than the page, and its hyphens were mended."""
    return r"\s*".join(re.escape(word).replace(r"\-", "[-\ufffe]") for word in some)


def find(text, wanted):
    """Start and end of some words in the text of a page, or None."""
    match = re.search(pattern(wanted.split()), text) if wanted else None
    return match and match.span()


def find_start(text, quote):
    """The first six words of a quote, or fewer when the page ends in the middle of them."""
    first = quote.split()[:6]
    if found := find(text, " ".join(first)):
        return found
    ends = (re.search(rf"{pattern(first[:n])}\s*$", text) for n in range(len(first) - 1, 0, -1))
    return next((match.span() for match in ends if match), None)


def find_quote(text, quote):
    """Start and end of a quote, and if it ends on this page. A long one goes on to the next page."""
    if whole := find(text, quote):
        return *whole, True
    first = find_start(text, quote)
    if not first:
        return None
    last = find(text[first[0] :], " ".join(quote.split()[-5:]))
    return first[0], first[0] + last[1] if last else len(text), bool(last)


def on_page(page, x, y):
    """A point as hundredths from the top left, also on a page that is turned or cut."""
    across, down = c_int(), c_int()
    raw.FPDF_PageToDevice(page, 0, 0, WHOLE, WHOLE, 0, x, y, byref(across), byref(down))
    return across.value / 100, down.value / 100


def lines(page, textpage, place):
    """One box [left, top, width, height] for each line of a piece of text. The library gives
    more than one box for a line with wide spaces, so boxes at the same height become one."""
    boxes = []
    for n in range(textpage.count_rects(place[0], place[1] - place[0])):
        left, bottom, right, top = textpage.get_rect(n)
        (x1, y1), (x2, y2) = on_page(page, left, top), on_page(page, right, bottom)
        x, y, right, low = min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)
        if boxes and abs((y + low) - (boxes[-1][1] + boxes[-1][3])) < low - y:
            before = boxes.pop()
            x, y = min(x, before[0]), min(y, before[1])
            right, low = max(right, before[2]), max(low, before[3])
        boxes.append((x, y, right, low))
    return [[round(n, 2) for n in (x, y, r - x, low - y)] for x, y, r, low in boxes if r - x > 0.3]


def place(pdf, number, wanted, where):
    """The boxes on one page. where(text) gives the part of its text that belongs to the clause."""
    page = flat_page(pdf, number - 1)
    textpage = page.get_textpage()
    text = textpage.get_text_range()
    part = where(text)
    if not part:
        return None, False
    start, end, ends_here = part
    near = find(text[start:end], wanted) or find(text[start : end + 300], wanted)
    boxes = {"page": number, "lines": lines(page, textpage, (start, end)), "word_lines": []}
    if near:
        boxes["word_lines"] = lines(page, textpage, (start + near[0], start + near[1]))
    return boxes, ends_here


def rest_of(quote):
    """On the next page the clause goes from the top to its last words."""
    last = " ".join(quote.split()[-5:])
    return lambda text: (0, end[1], True) if (end := find(text, last)) else None


def mark_row(pdf, row):
    mark = {"words": words(row), "lacks": lacks(row), "places": []}
    if not row["page"] or not row["quote"]:
        return mark
    number, quote = int(row["page"]), row["quote"]
    first, ends_here = place(pdf, number, mark["words"], lambda text: find_quote(text, quote))
    after = None
    if first and not ends_here and number < len(pdf):
        still_wanted = "" if first["word_lines"] else mark["words"]
        after, _ = place(pdf, number + 1, still_wanted, rest_of(quote))
    return mark | {"places": [boxes for boxes in (first, after) if boxes]}


def mark(pdf, rows):
    return {row["clause"]: mark_row(pdf, row) for row in rows}
