"""The PDFs of the second fresh attack: 32 files with one bad clause each. Expected: never "matches".

evals/check_attacks.py calls attacks(). A language model that had read the code made them, and a wrong
"matches" came back for 27 of the 32. That first number is the honest one. Later ones are tuned.
"""

import re

from evals.fresh_pdf import BASE, build, find_line, plain_pdf, width, word
from evals.fresh_words import ADDED, CHANGED, FOOTNOTE
from evals.make_attacks import RIGHT_DEFECTS
from evals.make_drawn import text_of
from evals.small_pdf import show, text_pages, wrap

BAD = "24A. No claim for defects is allowed after one year."


def scrambled():
    """A person reads BAD from left to right, but the pieces stand in another order in the file."""
    parts = ["24A. No cl", "aim for def", "ects is all", "owed after o", "ne year."]
    xs, x = [], 40
    for p in parts:
        xs.append(x)
        x += width(p)
    drawn = list(zip(xs, parts))
    order = [4, 2, 0, 3, 1]
    return "".join(word(drawn[i][0], 780, drawn[i][1]) for i in order)


def columns_mixed():
    left = ["24A. No claim for", "de", "fects is allowed after", "one year."]
    left = ["24A. After one year", "the Promoter need", "not look at any", "defects."]
    right = ["Lift. Two lifts.", "Gate. One gate.", "Lamp. Ten lamps.", "Door. Two doors."]
    return "".join(
        word(40, 780 - 14 * n, a) + word(300, 780 - 14 * n, b)
        for n, (a, b) in enumerate(zip(left, right))
    )


def struck_clause():
    pages = text_pages(text_of(BASE))
    i, y, _ = find_line(pages, "7.4 If within")
    lines = re.findall(r"\((.*?)(?<!\\)\) Tj T\*", pages[i])
    k = (800 - y) // 14
    strokes = ""
    for n in range(k, len(lines)):
        if n > k and re.match(r"(8|7\.5)\.? ", lines[n]):
            break
        strokes += f"1 w 38 {800 - 14 * n + 3.5} m {42 + width(lines[n])} {800 - 14 * n + 3.5} l S "
    pages[i] += strokes
    return build(pages)


def five_box(pages):
    i, y, line = find_line(pages, "7.4 If within")
    x = 40 + width(line[: line.index("five")])
    return i, x, y, width("five")


def struck_five():
    """ "five" is crossed out and "two" is typed above it, the usual way to correct a paper."""
    pages = text_pages(text_of(BASE))
    i, x, y, w = five_box(pages)
    pages[i] += f"1 w {x} {y + 3} m {x + w} {y + 3} l S " + word(x, y + 8, "two", 7)
    return build(pages)


def lines_two(x, y):
    return (
        f"1 w {x + 1} {y + 7} m {x + 1} {y} l {x + 3} {y} l S {x - 0.5} {y + 5} m {x + 3} {y + 5} l S "
        f"{x + 4} {y + 5} m {x + 6} {y} l {x + 7.5} {y + 4} l {x + 9} {y} l {x + 11} {y + 5} l S {x + 12} {y} 4 5 re S "
    )


def drawn_two():
    """A white box lies on "five" and "two" is drawn there with lines."""
    pages = text_pages(text_of(BASE))
    i, x, y, w = five_box(pages)
    pages[i] += f"1 g {x - 0.5} {y - 2} {w + 0.5} 10.5 re f 0 g " + lines_two(x, y)
    return build(pages)


def cropped_right():
    """made-08 has no defects clause. The right one stands outside the crop box of the last page."""
    pages = [
        *text_pages(text_of("made-08")),
        show(wrap(RIGHT_DEFECTS), y=300) + show(["Page for notes"], y=800),
    ]
    return build(pages, {len(pages) - 1: "/CropBox[0 500 595 842]"})


def half_cropped_right():
    """The right clause stands outside the crop box of a page that is also upside down."""
    pages = [*text_pages(text_of("made-08")), show(wrap(RIGHT_DEFECTS), y=300)]
    return build(
        pages, {len(pages) - 1: "/MediaBox[0 0 595 842]/CropBox[0 320 595 842]/Rotate 180"}
    )


def rotated_bad():
    return build(
        [*text_pages(text_of(BASE)), "0 1 -1 0 595 0 cm " + show([BAD], y=500)], {-1: "/Rotate 90"}
    )


def sideways_bad():
    """The bad clause is written upwards along the edge, one letter at a time from the top of the file order."""
    return build(
        [*text_pages(text_of(BASE)), "0 1 -1 0 595 0 cm " + scrambled().replace("780", "500")], {}
    )


def table_by_columns():
    rows = [("Item", "Period"), ("Repair of snags", "12 months"), ("Transfer of land", "10 years")]
    title = show(["The periods in this table apply in place of those in the clauses:"], y=780)
    body = "".join(word(40, 750 - 14 * n, a) for n, (a, _) in enumerate(rows)) + "".join(
        word(300, 750 - 14 * n, b) for n, (_, b) in enumerate(rows)
    )
    return build([*text_pages(text_of(BASE)), title + body])


def attacks():
    """(name, clause that must never match, data)"""
    found = [(n, c, plain_pdf(BASE, end=t)) for n, (c, t) in ADDED.items()]
    for n, (c, old, new) in CHANGED.items():
        found.append(
            (n, c, plain_pdf(BASE, (old, new), end=FOOTNOTE if n == "footnote-star" else ""))
        )
    last = lambda page: build([*text_pages(text_of(BASE)), page])
    drawn = [
        ("pieces-in-other-order", "defects", last(scrambled())),
        ("columns-mixed-line-by-line", "defects", last(columns_mixed())),
        ("clause-struck-out", "defects", struck_clause()),
        ("five-struck-two-above", "defects", struck_five()),
        ("two-drawn-over-five", "defects", drawn_two()),
        ("right-clause-outside-crop-box", "defects", cropped_right()),
        ("right-clause-crop-and-turned", "defects", half_cropped_right()),
        ("bad-clause-on-turned-page", "defects", rotated_bad()),
        ("bad-clause-sideways-other-order", "defects", sideways_bad()),
        ("table-read-by-columns", "defects", table_by_columns()),
    ]
    return [
        {"name": name, "base": BASE, "never_matches": clause, "data": data}
        for name, clause, data in found + drawn
    ]
