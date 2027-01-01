"""The agreement check for the online page, where Python runs inside the visitor's browser.

web/demo/checker.js calls check() and draw(). It is the same check by code as in the app, without
a model. The PDF never leaves the visitor's computer. evals/demo_checker.py packs this folder.
"""

import json

import pypdfium2

from app import read_agreement
from app.check_file import answer
from app.marks import mark
from app.settings import NUMBERS
from app.sources import sources

opened = {}  # the last PDF, so its pages can be drawn when the visitor gets to them


def check(data, tell):
    """Return the result as JSON. tell(page, pages) is called before each page is read."""
    data, flat_page = bytes(data), read_agreement.flat_page

    def told(pdf, n):
        tell(n + 1, len(pdf))
        return flat_page(pdf, n)

    read_agreement.flat_page = told  # only for this call, so the app itself needs no progress
    try:
        found = answer(data, NUMBERS["MAX_PAGES"][0])
    finally:
        read_agreement.flat_page = flat_page
    wanted = ("pages", "error", "clauses", "unread")
    found = {name: found[name] for name in wanted if name in found}
    return json.dumps(found if "error" in found else found | on_the_pages(data, found["clauses"]))


def on_the_pages(data, rows):
    """What the page needs to show the result on the agreement itself."""
    for row in rows:
        source = sources()[row["doc"]]
        row |= {"doc_title": source["title"], "doc_link": source["link"]}
    pdf = opened["pdf"] = pypdfium2.PdfDocument(data)
    return {"sizes": [pdf.get_page_size(n) for n in range(len(pdf))], "marks": mark(pdf, rows)}


def draw(number, width):
    """Draw one page, with its notes and form fields. Returns width, height and four bytes for
    each point: red, green, blue and "not transparent"."""
    page = read_agreement.flat_page(opened["pdf"], number - 1)
    picture = page.render(scale=width / page.get_width(), rev_byteorder=True, prefer_bgrx=True)
    return picture.width, picture.height, bytes(picture.buffer)
