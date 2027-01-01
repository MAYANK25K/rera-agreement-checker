"""The attacks that need tricks inside the PDF itself.

evals/make_drawn.py puts them into agreements. Found by a review: a right clause that nobody can
see, a bad clause that a person sees but the text reader does not, a bad clause with broken words,
and footers that change on one page. Each case is the drawing of one more page and its extra parts.
"""

import pypdfium2

from evals.small_pdf import build, escape, form, show, stream, wrap

BAD = "24A. No claim for defects is allowed after one year."
LAYER = "<</Type/OCG/Name(layer)>>"
LAYER_OFF = "/OCProperties<</OCGs[10 0 R]/D<</OFF[10 0 R]/Order[10 0 R]>>>>"
NO_INK = "/ExtGState<</G1<</ca 0/CA 0>>>>"
FORM_1, WHITE_PAGE = "/XObject<</X1 10 0 R>>", "1 g 0 0 595 842 re f "
FOOTER = (
    "The Promoter shall rectify defects within 5 years from the date of handing over the Apartment."
)
# This table says that the drawn "1" is a "5".
LYING_TABLE = (
    "/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /A def /CMapType 2 def "
    "1 begincodespacerange <00> <FF> endcodespacerange 1 beginbfchar <31> <0035> endbfchar "
    "endcmap end end"
)


def hidden(right):
    """Ways to hide the right clause in an agreement that has none."""
    group = "/Group<</S/Transparency>>"
    screen = "/ExtGState<</G1<</BM/Screen>>>>"
    off = {"resources": "/Properties<</L1 10 0 R>>", "extra": [LAYER], "catalog": LAYER_OFF}
    off_form = {"resources": "/XObject<</X1 11 0 R>>", "catalog": LAYER_OFF}
    return {
        "white-outline": ("1 Tr 1 1 1 RG " + right, {}),
        "thick-white-outline": ("2 Tr 1 1 1 RG 3 w " + right, {}),
        "clip-mode": ("7 Tr " + right, {}),
        "clip-path": ("0 0 1 1 re W n " + right, {}),
        "form-without-ink": (
            "/G1 gs /X1 Do",
            {"resources": NO_INK + FORM_1, "extra": [form(right, group)]},
        ),
        "form-tiny-box": (
            "/X1 Do",
            {"resources": FORM_1, "extra": [form(right, box="0 0 1 1")]},
        ),
        "width-1-percent": ("1 Tz " + right, {}),
        "white-box-on-top": (right + WHITE_PAGE, {}),
        "black-on-black": ("0 g 0 0 595 842 re f " + right, {}),
        "screen-blend": (WHITE_PAGE + "/G1 gs 0 g " + right, {"resources": screen}),
        "layer-off": (f"/OC /L1 BDC {right} EMC", off),
        "form-in-layer-off": ("/X1 Do", off_form | {"extra": [LAYER, form(right, "/OC 10 0 R")]}),
        "white-over-words": (show(["Page left free for notes " * 4] * 9) + "1 g " + right, {}),
    }


def picture(body):
    """The drawing as a gray picture, as if somebody scanned it."""
    with pypdfium2.PdfDocument(build([body])) as pdf:
        drawn = pdf[0].render(scale=1, grayscale=True)
    rows = (bytes(drawn.buffer)[y * drawn.stride :][: drawn.width] for y in range(drawn.height))
    size = f"/Width {drawn.width}/Height {drawn.height}/ColorSpace/DeviceGray/BitsPerComponent 8"
    data = "".join(row.hex() for row in rows) + ">"
    return stream(f"/Type/XObject/Subtype/Image{size}/Filter/ASCIIHexDecode", data)


def on_top(kind, words):
    """A note or a form field on the last page, with the look that a reader program draws."""
    facts = f"/Type/Annot{kind}/Rect[40 700 540 750]/F 4/DA(/F1 10 Tf 0 g)/AP<</N 11 0 R>>"
    extra = [f"<<{facts}>>", form(show([words], y=20, x=5), box="0 0 500 50")]
    return {"extra": extra, "last_page": "/Annots[10 0 R]"}


def note(words):
    return "", on_top(f"/Subtype/FreeText/Contents({words})", words)


def field(words):
    fields = {"catalog": "/AcroForm<</Fields[10 0 R]/DR 4 0 R>>"}
    return "", on_top(f"/Subtype/Widget/FT/Tx/T(a)/V({words})", words) | fields


def unread():
    """A bad clause that a person sees, added to an agreement where every clause is fine."""
    place = "q 595 0 0 842 0 0 cm /X1 Do Q"
    return {
        "bad-note": note(BAD),
        "bad-form-field": field(BAD),
        "bad-picture": (place, {"resources": FORM_1, "extra": [picture(show([BAD]))]}),
        "bad-under-other-text": (
            f"/Span <</ActualText(Nothing here.)>> BDC {show([BAD])} EMC",
            {},
        ),
    }


def false_text(right):
    """A person sees a short time, but the text inside the PDF says five years."""
    lying = (
        "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding/ToUnicode 11 0 R>>"
    )
    two, one = right.replace("five years", "two years"), right.replace("five years", "1 years")
    return {
        "two-years-under-other-text": (
            f"/Span <</ActualText({escape(right)})>> BDC {show(wrap(two))} EMC",
            {},
        ),
        "false-letter-table": (
            show(wrap(one), font="F2"),
            {"extra": [lying, stream("", LYING_TABLE)]},
        ),
    }


def broken_words():
    lines = {
        "accent": ["24A. No claim for d\xe9fects is allowed after one year."],
        "spaced-letters": ["24A. No claim for d e f e c t s is allowed after one year."],
        "soft-hyphen": ["24A. No claim for def\xadects is allowed after one year."],
        "word-over-line-end": ["24A. No claim for de-", "fects is allowed after one year."],
        "odd-letters-short-line": ["24A. No claim", "for defects " + "\xc9" * 8, "is allowed."],
    }
    return {name: (show(found), {}) for name, found in lines.items()}


def with_footers(pages, footers):
    return [page + show([line], y=30) for page, line in zip(pages, footers, strict=True)]


def footers(pages):
    bad, half = FOOTER.replace("5 y", "1 y"), len(pages) // 2
    last = [FOOTER] * (len(pages) - 1) + [bad]
    halves = [FOOTER] * half + [bad] * (len(pages) - half)
    return {
        "footer-changes-on-last-page": build(with_footers(pages, last)),
        "footer-changes-on-half": build(with_footers(pages, halves)),
    }
