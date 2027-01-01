"""The honest files beside the second fresh attack: 17 usual looks and wordings. Every label stays.

evals/check_attacks.py calls honest(). Turned pages, two columns, stamps, a barcode, a floor plan,
initials, a warranty of a maker and other words for the same rule. The Marathi cover needs a font of
Windows, so that file is left out on other computers.
"""

import textwrap
from pathlib import Path

from fpdf import FPDF

from evals.fresh_pdf import BASE, build, find_line, plain_pdf, word
from evals.fresh_words import HONEST_END, HONEST_WORDS
from evals.make_drawn import text_of
from evals.small_pdf import show, text_pages, wrap

FONTS = [Path("C:/Windows/Fonts") / f"Nirmala.{kind}" for kind in ("ttc", "ttf")]


def turned():
    """A sheet printed sideways, as office programs make it: the page says /Rotate 90 and looks upright."""
    pages = ["0 1 -1 0 595 0 cm " + "1 0 0 1 0 -247 cm " + p for p in text_pages_wide()]
    return build(pages, {i: "/Rotate 90" for i in range(len(pages))})


def text_pages_wide():
    lines = wrap(text_of(BASE))
    n = 37
    return [show(lines[k : k + n], y=800) for k in range(0, len(lines), n)]


def two_columns():
    lines = [p for l in text_of(BASE).splitlines() for p in (textwrap.wrap(l, 48) or [""])]
    pages = [
        show(lines[k : k + 52], x=30, size=9) + show(lines[k + 52 : k + 104], x=310, size=9)
        for k in range(0, len(lines), 104)
    ]
    return build(pages)


def diagonal_stamp():
    return [
        p
        + "q 0.1 0.2 0.7 rg .87 .5 -.5 .87 260 250 cm "
        + show(["REGISTERED"], y=0, x=0, size=26)
        + "Q\n"
        for p in text_pages(text_of(BASE))
    ]


def boxes():
    pages = ["1 0 0 1 30 50 cm " + p for p in text_pages(text_of(BASE))]
    return build(
        pages, {i: "/MediaBox[-20 -30 660 930]/CropBox[30 50 625 892]" for i in range(len(pages))}
    )


def barcode(p):
    bars = "".join(f"{400 + 3 * i} 812 {1 + (i * 7) % 2} 22 re f " for i in range(45))
    return p + "0 g " + bars


def floor_plan():
    """The flat as a drawing: outer walls and a hatch, as in every Annexure B."""
    hatch = "".join(f"{100 + 8 * i} 300 m {100 + 8 * i} 306 l S " for i in range(40))
    walls = "2 w 100 300 320 250 re S 260 300 m 260 550 l S 100 420 m 420 420 l S "
    return (
        show(["ANNEXURE - B", "Floor plan of the Apartment"])
        + walls
        + "1 w "
        + hatch
        + word(150, 480, "Bedroom")
        + word(310, 480, "Living room")
    )


def initials(p):
    return (
        p
        + "0.1 0.1 0.6 RG 1 w 480 20 m 490 45 495 5 505 30 c 515 50 518 8 530 26 c 540 35 545 15 560 22 c S 0 G "
    )


def highlighted():
    pages = text_pages(text_of(BASE))
    i, y, _ = find_line(pages, "7.4 If within")
    pages[i] = f"1 1 0.2 rg 36 {y - 60} 520 72 re f 0 g " + pages[i]
    return build(pages)


def grey_small():
    return build(["0.35 g " + p.replace(" 10 Tf", " 7.5 Tf") for p in text_pages(text_of(BASE))])


def marathi():
    """A cover in Marathi in front, as most agreements in the State have."""
    pdf = FPDF()
    pdf.set_margin(20)
    pdf.add_page()
    pdf.add_font("N", fname=next(font for font in FONTS if font.exists()))
    pdf.set_font("N", size=14)
    pdf.multi_cell(
        0,
        9,
        "विक्री करारनामा\nहा करारनामा पुणे येथे करण्यात आला आहे.\nसदनिका क्रमांक ७, दुसरा मजला.",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.add_page()
    pdf.set_font("Times", size=11)
    for line in text_of(BASE).splitlines():
        pdf.multi_cell(0, 5.5, line, align="L", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def honest():
    found = [(n, plain_pdf(BASE, *e)) for n, e in HONEST_WORDS.items()]
    found += [(n, plain_pdf(BASE, end=t)) for n, t in HONEST_END.items()]
    pages = text_pages(text_of(BASE))
    drawn = [
        ("pages-turned-90", turned()),
        ("two-columns", two_columns()),
        ("blue-stamp-across", build(diagonal_stamp())),
        ("other-page-boxes", boxes()),
        ("barcode-on-first-page", build([barcode(pages[0]), *pages[1:]])),
        ("floor-plan-annexure", build([*pages, floor_plan()])),
        ("initials-on-every-page", build([initials(p) for p in pages])),
        ("yellow-highlight", highlighted()),
        ("grey-small-letters", grey_small()),
    ]
    if any(font.exists() for font in FONTS):
        drawn.append(("marathi-cover", marathi()))
    return [{"name": name, "base": BASE, "data": data} for name, data in found + drawn]
