"""Finds letters that somebody struck out with a line, or covered with a white patch.

app/read_agreement.py calls it. The text of the PDF still has these letters, but a person knows that
they do not count any more. So they count as hidden. A patch made of a picture is not found.
"""

import re
from ctypes import byref, c_uint, c_void_p, cast

from pypdfium2 import raw

from app.hidden_text import CONTRAST, LIGHTEST, loose_box, points

# A line through a word runs in the middle part of its height. Lower down the feet of the letters
# in "may" and "per" touch each other, and an underline is lower still.
TOP, BOTTOM = 0.2, 0.6
MOST_CORNERS = 6  # a patch is a box. A signature has far more corners
WORD = re.compile(r"[A-Za-z0-9]{2,}")


def is_struck(page, rows, boxes):
    """True when a row in the middle is as dark as the letters, also between the letters."""
    left, bottom, right, top = zip(*boxes, strict=True)
    word = points(page, rows, (min(left), min(bottom), max(right), max(top)))
    if not word or len(word[0]) < len(word) / 2:
        return False  # nothing is drawn, or the word is written upwards
    darkest = min(map(min, word))
    middle = word[int(len(word) * TOP) : int(len(word) * BOTTOM) + 1]
    return any(max(row) - darkest < CONTRAST for row in middle)


def struck_letters(page, rows, text):
    letters = "".join(chr(raw.FPDFText_GetUnicode(text, n)) for n in range(text.count_chars()))
    found = set()
    for word in WORD.finditer(letters):
        span = range(*word.span())
        if is_struck(page, rows, [text.get_charbox(n) for n in span]):
            found |= set(span)
    return found


def address(part):
    return cast(part, c_void_p).value


def is_patch(part):
    """A filled white box. A yellow marker or a box that lets the words through is none."""
    colour = [c_uint() for _ in range(4)]
    raw.FPDFPageObj_GetFillColor(part, *(byref(piece) for piece in colour))
    return (
        part.type == raw.FPDF_PAGEOBJ_PATH
        and raw.FPDFPath_CountSegments(part) <= MOST_CORNERS
        and all(piece.value >= LIGHTEST for piece in colour)
    )


def covered_letters(page, text):
    """The letters with a white patch that was drawn after them."""
    parts = list(page.get_objects(max_depth=1))
    patches = [(order, part.get_bounds()) for order, part in enumerate(parts) if is_patch(part)]
    if not patches:
        return set()
    orders, found = {address(part): order for order, part in enumerate(parts)}, set()
    for n in range(text.count_chars()):
        order = orders.get(address(raw.FPDFText_GetTextObject(text, n)), len(parts))
        left, bottom, right, top = loose_box(text, n)
        x, y = (left + right) / 2, (bottom + top) / 2
        for after, box in patches:
            if after > order and box[0] < x < box[2] and box[1] < y < box[3]:
                found.add(n)
    return found


def changed_letters(page, rows):
    text = page.get_textpage()
    return struck_letters(page, rows, text) | covered_letters(page, text)
