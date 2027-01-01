"""The agreement check for the online page, where Python runs inside the visitor's browser.

web/demo/checker.js calls check(). It is the same check by code as in the app, without a model. The
PDF never leaves the visitor's computer. evals/demo_checker.py packs this folder for the browser.
"""

import json

from app import read_agreement
from app.check_file import answer
from app.settings import NUMBERS
from app.sources import sources


def check(data, tell):
    """Return the result as JSON. tell(page, pages) is called before each page is read."""
    flat_page = read_agreement.flat_page

    def told(pdf, n):
        tell(n + 1, len(pdf))
        return flat_page(pdf, n)

    read_agreement.flat_page = told  # only for this call, so the app itself needs no progress
    try:
        found = answer(bytes(data), NUMBERS["MAX_PAGES"][0])
    finally:
        read_agreement.flat_page = flat_page
    for row in found.get("clauses", []):
        source = sources()[row["doc"]]
        row |= {"doc_title": source["title"], "doc_link": source["link"]}
    wanted = ("pages", "error", "clauses", "unread")
    return json.dumps({name: found[name] for name in wanted if name in found})
