"""Puts the tricks of evals/drawn_attacks.py into made agreements, and makes normal files beside them.

evals/check_attacks.py calls it, and nothing is written to the disk. In made-01 every clause is fine.
made-08 has no clause about defects. The normal files have a logo, a stamp, a form field with a
name, a border or a broken word at the line end, as honest agreements do.
"""

import json

from evals import drawn_attacks as tricks
from evals.make_agreements import agreement_text
from evals.make_attacks import MADE, RIGHT_DEFECTS
from evals.small_pdf import build, show, text_pages, wrap

FINE, NO_DEFECTS = "made-01", "made-08"
BROKEN = [("rectified", "recti-\nfied"), ("possession", "posses-\nsion")]


def text_of(name):
    plan = json.loads((MADE.parent / "edits.json").read_text(encoding="utf-8"))
    return agreement_text(plan, name)


def cases(base, found, kind, **facts):
    pages = text_pages(text_of(base))
    return [
        {"name": f"{kind}-{name}", "base": base, "data": build([*pages, drawing], **more)} | facts
        for name, (drawing, more) in found.items()
    ]


def attacks():
    right, bad = show(wrap(RIGHT_DEFECTS)), {"never_matches": "defects"}
    feet = tricks.footers(text_pages(text_of(FINE)))
    return [
        *cases(NO_DEFECTS, tricks.hidden(right), "hidden", **bad),
        *cases(FINE, tricks.unread(), "unread", **bad),
        *cases(NO_DEFECTS, tricks.false_text(RIGHT_DEFECTS), "unread", **bad),
        *cases(FINE, tricks.broken_words(), "broken", **bad),
        *({"name": name, "base": FINE, "data": data} | bad for name, data in feet.items()),
    ]


def on_every_page(before, after=""):
    return [f"{before}{page}{after}" for page in text_pages(text_of(FINE))]


def normal():
    """Honest files, so every label must stay as it is in the clean agreement."""
    logo = {"resources": tricks.FORM_1, "extra": [tricks.picture(show(["ABC"], size=90))]}
    words = text_of(FINE)
    for old, new in BROKEN:
        words = words.replace(old, new)
    dark_title = "0 g 30 808 300 26 re f 1 g " + show(["AGREEMENT FOR SALE"], y=816) + "0 g "
    pages = {
        "logo": build(on_every_page("q 60 0 0 60 500 770 cm /X1 Do Q "), **logo),
        # Below the text, because a white picture on top of words really hides them.
        "stamp": build(on_every_page("", "q 130 0 0 60 400 5 cm /X1 Do Q"), **logo),
        "border": build(on_every_page("20 20 555 802 re S ")),
        "dark-title": build(on_every_page(dark_title)),
        "light-watermark": build(
            on_every_page("0.85 g " + show(["DRAFT"], y=400, x=200, size=60) + "0 g ")
        ),
        "broken-at-line-end": build(text_pages(words)),
    }
    drawing, more = tricks.field("Name of the Allottee: Example Person")
    pages["name-in-a-field"] = build([*on_every_page(""), drawing], **more)
    return [{"name": name, "base": FINE, "data": data} for name, data in pages.items()]
