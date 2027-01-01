"""Reads the PDF of an agreement: all its text, the text that a person sees, and what we cannot read.

app/check_file.py and app/check.py call it. Notes and filled form fields are not part of the page in
a PDF, but a person sees them. So they are drawn into the page first, only in memory.
"""

import pypdfium2
from pypdfium2 import raw

from app.changed_ink import changed_letters
from app.hidden_text import draw, seen_text
from app.unread_words import has_unread_words
from data.get_docs import fix_hyphens


def flat_page(pdf, n):
    """The page with its notes and form fields in it. The library needs the page opened again."""
    page = pdf[n]
    raw.FPDFPage_Flatten(page, raw.FLAT_NORMALDISPLAY)
    page.close()
    return pdf[n]


def read_agreement(file):
    """`texts` and `seen` are {page: text}. `seen` is None when nothing is hidden. `unread` lists the
    pages with words that we could not read."""
    texts, seen, unread, some_hidden = {}, {}, [], False
    with pypdfium2.PdfDocument(file) as pdf:
        for n in range(len(pdf)):
            page = flat_page(pdf, n)
            texts[n + 1] = fix_hyphens(page.get_textpage().get_text_range())
            rows = draw(page)
            changed = changed_letters(page, rows)
            seen[n + 1], hidden = seen_text(page, rows, changed)
            some_hidden = some_hidden or bool(hidden)
            if has_unread_words(page, rows, hidden - changed):
                unread.append(n + 1)
    return {"texts": texts, "seen": seen if some_hidden else None, "unread": unread}
