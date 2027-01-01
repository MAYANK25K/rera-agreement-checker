"""Finds words that a person sees on the page but the text of the PDF does not hold.

app/read_agreement.py calls it. Such words can be a picture, or letters drawn as lines. We do not
read them. We only say that they are there, so that no clause is called fine without them. Every
letter that we did read is wiped from the drawing. What is left and looks like a line of words counts.
"""

from ctypes import POINTER, byref, c_ulong, c_ushort, cast

from pypdfium2 import raw

from app.hidden_text import LIGHTEST, loose_box, place

# A line of words changes from dark to light many times, over the height of a letter. In the six
# public agreements what is left changes at most 9 times, and real words at least 35 times.
CHANGES, HEIGHT = 20, 4
DARK_OR_LIGHT = bytes(int(point >= LIGHTEST) for point in range(256))
# Programs put a hyphen or "fi" under a drawn letter. More letters than this are another text.
MOST_UNDER = 4


def wipe_letters(page, rows, hidden):
    """Wipe each seen letter, a little wider than its box. Returns new rows."""
    text, rows = page.get_textpage(), [bytearray(row) for row in rows]
    for n in set(range(text.count_chars())) - hidden:
        left, bottom, right, top = loose_box(text, n)
        corners = place(page, rows, left, bottom), place(page, rows, right, top)
        (x1, x2), (y1, y2) = (sorted(side) for side in zip(*corners, strict=True))
        x1, x2 = max(x1 - 2, 0), min(x2 + 3, len(rows[0]))
        for row in rows[max(y1 - 2, 0) : max(y2 + 3, 0)] if x1 < x2 else ():
            row[x1:x2] = b"\xff" * (x2 - x1)
    return rows


def has_line_of_words(rows):
    """The bars of a barcode and the strokes of a plan look the same in each row. Letters do not."""
    rows = [bytes(row).translate(DARK_OR_LIGHT) for row in rows]
    full = [row.count(b"\0\1") >= CHANGES for row in rows]
    return any(
        all(full[n : n + HEIGHT]) and rows[n] != rows[n + HEIGHT - 1]
        for n in range(len(rows) - HEIGHT + 1)
    )


def text_under(mark):
    """The text that a PDF gives for a drawn part in place of its letters (/ActualText)."""
    size = c_ulong()
    found = raw.FPDFPageObjMark_GetParamStringValue(mark, b"ActualText", None, 0, byref(size))
    if not found or not size.value:
        return ""
    letters = (c_ushort * (size.value // 2 + 1))()
    room = cast(letters, POINTER(raw.FPDF_WCHAR))
    raw.FPDFPageObjMark_GetParamStringValue(mark, b"ActualText", room, size.value, byref(size))
    return bytes(letters).decode("utf-16-le", "replace").strip("\0")


def has_other_text(page):
    """True when the text that we get is not the text that is drawn."""
    for part in page.get_objects(filter=[raw.FPDF_PAGEOBJ_TEXT], max_depth=15):
        marks = (raw.FPDFPageObj_GetMark(part, n) for n in range(raw.FPDFPageObj_CountMarks(part)))
        if any(len(text_under(mark)) > MOST_UNDER for mark in marks):
            return True
    return False


def has_unread_words(page, rows, hidden):
    return has_other_text(page) or has_line_of_words(wipe_letters(page, rows, hidden))
