"""Finds text that the PDF holds but a person cannot see on the page, such as white or tiny words.

app/check_file.py and app/check.py call it. A builder could hide the right clause in white, and a
check that reads only the text would call it fine. So we check twice: all text, and only the text
that can be seen. It does not see a picture on top of the text, or dark text on a dark box.
"""

from ctypes import byref, c_uint

import pypdfium2
from pypdfium2 import raw

from data.get_docs import fix_hyphens

UNSEEN = "The PDF holds text for this clause that a person cannot see on the page."
# Letters of 6 points can still be read, so these are far smaller. Pages are white, so very light
# letters cannot be seen: 255 is white, and the eye sees green best and blue least.
SMALLEST, LIGHTEST = 4, 210


def is_hidden(text, n, page_box):
    """Look at one letter: its height, its place, its colour, and if it is drawn at all."""
    box = raw.FS_RECTF()
    raw.FPDFText_GetLooseCharBox(text, n, byref(box))
    left, bottom, right, top = page_box
    outside = box.right < left or box.left > right or box.top < bottom or box.bottom > top
    red, green, blue, ink = (c_uint(255) for _ in range(4))
    raw.FPDFText_GetFillColor(text, n, *(byref(part) for part in (red, green, blue, ink)))
    light = 0.3 * red.value + 0.59 * green.value + 0.11 * blue.value
    mode = raw.FPDFTextObj_GetTextRenderMode(raw.FPDFText_GetTextObject(text, n))
    return (
        outside
        or abs(box.top - box.bottom) < SMALLEST
        or light >= LIGHTEST
        or ink.value < 255 - LIGHTEST
        or mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE
    )


def seen_text(page):
    """The text without the hidden letters, and how many were hidden."""
    text, box, kept, hidden = page.get_textpage(), page.get_bbox(), [], 0
    for n in range(text.count_chars()):
        letter = chr(raw.FPDFText_GetUnicode(text, n))
        # Spaces and line ends have no size of their own.
        if not letter.isspace() and is_hidden(text, n, box):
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
