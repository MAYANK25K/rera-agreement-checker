"""Finds text that the PDF holds but a person cannot see on the page, such as white or tiny words.

app/check_file.py and app/check.py call it. A builder could hide the right clause in white, and a
check that reads only the text would call it fine. So each page is drawn, and a letter counts only
when its place on the drawing has dark and light points. Then we check twice: all text, and seen text.
"""

from ctypes import byref, c_int, c_uint

import pypdfium2
from pypdfium2 import raw

from data.get_docs import fix_hyphens

UNSEEN = "The PDF holds text for this clause that a person cannot see on the page."
# Letters of 6 points can still be read, so these are far smaller. Pages are white, so very light
# letters cannot be seen: 255 is white, and the eye sees green best and blue least.
SMALLEST, LIGHTEST = 4, 210
# The page is drawn with this many points for each PDF point. A letter needs this much difference
# between its darkest and its lightest point (0 is black, 255 is white).
SCALE, CONTRAST = 2, 45


def is_faint(text, n):
    """Look at how one letter is written. The drawing cannot show this when the letter stands on
    top of other words or of a scanned picture, because there is ink at its place anyway."""
    box = raw.FS_RECTF()
    raw.FPDFText_GetLooseCharBox(text, n, byref(box))
    red, green, blue, ink = (c_uint(255) for _ in range(4))
    raw.FPDFText_GetFillColor(text, n, *(byref(part) for part in (red, green, blue, ink)))
    light = 0.3 * red.value + 0.59 * green.value + 0.11 * blue.value
    mode = raw.FPDFTextObj_GetTextRenderMode(raw.FPDFText_GetTextObject(text, n))
    return (
        abs(box.top - box.bottom) < SMALLEST
        or light >= LIGHTEST
        or ink.value < 255 - LIGHTEST
        or mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE
    )


def draw(page):
    """The page as rows of gray points."""
    image = page.render(scale=SCALE, grayscale=True)
    data = bytes(image.buffer)
    starts = range(0, image.height * image.stride, image.stride)
    return [data[start : start + image.width] for start in starts]


def place(page, rows, x, y):
    """Where a point of the page is on the drawing. The library knows about turned and cut pages."""
    across, down = c_int(), c_int()
    size = len(rows[0]), len(rows)
    raw.FPDF_PageToDevice(page, 0, 0, *size, 0, x, y, byref(across), byref(down))
    return across.value, down.value


def has_contrast(page, rows, box):
    left, bottom, right, top = box
    corners = place(page, rows, left, bottom), place(page, rows, right, top)
    (x1, x2), (y1, y2) = (sorted(side) for side in zip(*corners, strict=True))
    points = [row[max(x1, 0) : x2 + 1] for row in rows[max(y1, 0) : y2 + 1]]
    points = [row for row in points if row]
    return bool(points) and max(map(max, points)) - min(map(min, points)) >= CONTRAST


def seen_text(page):
    """The text without the hidden letters, and how many were hidden."""
    text, rows, kept, hidden = page.get_textpage(), draw(page), [], 0
    for n in range(text.count_chars()):
        letter = chr(raw.FPDFText_GetUnicode(text, n))
        # Spaces have no ink. A line such as "_" is dark all over, so it has no contrast.
        faint = not letter.isspace() and letter.isprintable() and is_faint(text, n)
        if faint or (letter.isalnum() and not has_contrast(page, rows, text.get_charbox(n))):
            hidden += 1
        else:
            kept.append(letter)
    return fix_hyphens("".join(kept)), hidden


def seen_pages(file):
    """The page texts that a person can see, or None when nothing is hidden."""
    with pypdfium2.PdfDocument(file) as pdf:
        found = {n: seen_text(page) for n, page in enumerate(pdf, 1)}
    if not any(hidden for _, hidden in found.values()):
        return None
    return {n: text for n, (text, _) in found.items()}


def trust_only_seen(everything, seen):
    """Compare both results of each clause. Hidden text can make a clause worse, never better."""
    results = {}
    for clause, found in seen.items():
        other = everything[clause]
        if found["label"] in ("differs", other["label"]):
            results[clause] = found
        elif other["label"] == "differs":
            results[clause] = other | {"reason": f"{UNSEEN} {other['reason']}"}
        else:
            quoted = other if other["quote"] else found
            results[clause] = quoted | {"label": "not sure", "reason": UNSEEN}
    return results
