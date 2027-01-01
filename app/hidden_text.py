"""Finds text that the PDF holds but a person cannot see on the page, such as white or tiny words.

app/read_agreement.py and app/check.py call it. A builder could hide the right clause in white, and a
check that reads only the text would call it fine. So each page is drawn, and a letter counts only
when its place on the drawing has dark and light points. Then we check twice: all text, and seen text.
"""

from ctypes import byref, c_int, c_uint
from math import sqrt

from pypdfium2 import raw

from data.get_docs import fix_hyphens

UNSEEN = "The PDF holds text for this clause that is hidden, covered or struck out on the page."
# Letters of 6 points can still be read, so these are far smaller. Pages are white, so very light
# letters cannot be seen: 255 is white, and the eye sees green best and blue least.
SMALLEST, LIGHTEST = 4, 210
# The page is drawn with this many points for each PDF point. A letter needs this much difference
# between its darkest and its lightest point (0 is black, 255 is white).
SCALE, CONTRAST = 2, 45
DARK = 128
# About one page of A2 size. A page of five metres would else need gigabytes of memory. On a larger
# page small letters get too few points, so they count as hidden: a doubt, never "fine".
MOST_POINTS = 8_000_000


def is_light(text, n):
    red, green, blue, ink = (c_uint(255) for _ in range(4))
    raw.FPDFText_GetFillColor(text, n, *(byref(part) for part in (red, green, blue, ink)))
    light = 0.3 * red.value + 0.59 * green.value + 0.11 * blue.value
    return light >= LIGHTEST or ink.value < 255 - LIGHTEST


def loose_box(text, n):
    """The place of a letter with the free room around it: left, bottom, right, top."""
    box = raw.FS_RECTF()
    raw.FPDFText_GetLooseCharBox(text, n, byref(box))
    return box.left, box.bottom, box.right, box.top


def draw(page):
    """The page as rows of gray points."""
    width, height = page.get_size()
    scale = min(SCALE, sqrt(MOST_POINTS / (width * height)))
    image = page.render(scale=scale, grayscale=True)
    data = bytes(image.buffer)
    starts = range(0, image.height * image.stride, image.stride)
    return [data[start : start + image.width] for start in starts]


def place(page, rows, x, y):
    """Where a point of the page is on the drawing. The library knows about turned and cut pages."""
    across, down = c_int(), c_int()
    size = len(rows[0]), len(rows)
    raw.FPDF_PageToDevice(page, 0, 0, *size, 0, x, y, byref(across), byref(down))
    return across.value, down.value


def points(page, rows, box, more=0):
    """The gray points inside a box of the page, as pieces of rows. `more` makes the box wider."""
    left, bottom, right, top = box
    corners = place(page, rows, left, bottom), place(page, rows, right, top)
    (x1, x2), (y1, y2) = (sorted(side) for side in zip(*corners, strict=True))
    wide = slice(max(x1 - more, 0), max(x2 + more + 1, 0))
    return [row[wide] for row in rows[max(y1 - more, 0) : max(y2 + more + 1, 0)] if row[wide]]


def is_hidden(page, rows, text, n):
    """How the letter is written comes first. The drawing cannot show that when the letter stands
    on top of other words or of a scanned picture, because there is ink at its place anyway."""
    box = loose_box(text, n)
    mode = raw.FPDFTextObj_GetTextRenderMode(raw.FPDFText_GetTextObject(text, n))
    height, width = abs(box[3] - box[1]), abs(box[2] - box[0])
    # On a sideways page the height of a letter is its width here, so the larger side counts.
    if max(height, width) < SMALLEST or mode == raw.FPDF_TEXTRENDERMODE_INVISIBLE:
        return True
    if is_light(text, n):  # a white title on a dark bar can be read, so look around the letter
        around = b"".join(points(page, rows, box, more=2))
        return not around or sum(around) / len(around) >= DARK
    if not chr(raw.FPDFText_GetUnicode(text, n)).isalnum():
        return False  # a line such as "_" is dark all over, so it has no contrast
    found = points(page, rows, text.get_charbox(n))
    return not found or max(map(max, found)) - min(map(min, found)) < CONTRAST


def seen_text(page, rows, changed=frozenset()):
    """The text without the hidden letters, and the numbers of the hidden letters. `changed` are
    letters that are struck out or covered (app/changed_ink.py), so they count as hidden too."""
    text, kept, hidden = page.get_textpage(), [], set()
    for n in range(text.count_chars()):
        letter = chr(raw.FPDFText_GetUnicode(text, n))
        ink = not letter.isspace() and letter.isprintable()
        gone = n in changed and letter.isalnum()
        if gone or (ink and is_hidden(page, rows, text, n)):
            hidden.add(n)
        else:
            kept.append(letter)
    return fix_hyphens("".join(kept)), hidden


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
