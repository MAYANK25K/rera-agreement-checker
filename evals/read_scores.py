"""Scores the text that a PDF reader gave for one page.

evals/compare_readers.py calls it for every reader on the same 10 pages. It is a separate file
so the tests can check the scores without installing any reader.
"""

import re
import unicodedata
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path

from data.get_docs import DATA, read_pages
from evals.check_labels import read_rows, squeeze
from evals.metrics import label_sources

EVALS = Path(__file__).parent
# Typed from the page image of rules-2019-amendment page 1, whose text layer is unreadable.
MARATHI_PAGE = ("rules-2019-amendment", 1)
MARATHI = [
    "महाराष्ट्र शासन राजपत्र",
    "असाधारण भाग चार",
    "प्राधिकृत प्रकाशन",
    "गृहनिर्माण विभाग",
    "अधिसूचना",
    "स्थावर संपदा (विनियमन व विकास) अधिनियम",
]
# Page headers, footers and letterheads. They are not part of any rule. The second one is the
# Marathi gazette header in an old font that a text layer cannot map to letters.
NOISE = [
    "THE GAZETTE OF INDIA",
    "¨É½þÉ®úÉ¹]Åõ",
    "शासन राजपत्र",
    "DIRECTORATE OF GOVERNMENT PRINTING",
    "Housefin Bhavan",
]


def plain(text):
    """Markdown marks are not words of the page, so they must not count for or against a reader."""
    text = re.sub(r"^(#+|-) ", "", text, flags=re.MULTILINE)
    text = re.sub(r"^[|:-]+$", "", text, flags=re.MULTILINE)
    return re.sub(r"\*\*|\||<!-- image -->", "", text)


def flat(text):
    """One form for every Unicode letter, no spaces: so only real reading mistakes count."""
    return squeeze(unicodedata.normalize("NFC", plain(text)))


def same_words(reference, text):
    """Share of words in the same order, from 0 to 1. Case and line breaks do not count."""
    words = [re.findall(r"\w+", t.lower()) for t in (reference, text)]
    return SequenceMatcher(None, *words, autojunk=False).ratio()


@cache
def all_quotes():
    rows = read_rows(EVALS / "questions.csv")
    found = [source for row in rows for source in label_sources(row)]
    found += [(r["doc"], r["page"], r["quote"]) for r in read_rows(DATA / "protected.csv")]
    return found


def quotes_on(doc, page):
    """Every label quote that names this page."""
    return [quote for d, p, quote in all_quotes() if d == doc and p == str(page)]


def typed_page(doc, page):
    file = DATA / "typed" / f"{doc}.txt"
    return read_pages(file).get(page) if file.exists() else None


def score_page(doc, page, text):
    text_flat = flat(text)
    quotes = quotes_on(doc, page)
    scores = {"quotes": len(quotes), "quotes_found": sum(flat(q) in text_flat for q in quotes)}
    if (doc, page) == MARATHI_PAGE:
        scores["marathi"] = len(MARATHI)
        scores["marathi_found"] = sum(flat(p) in text_flat for p in MARATHI)
    else:
        scores["noise_lines"] = sum(flat(n) in text_flat for n in NOISE)
    if typed := typed_page(doc, page):
        scores["same_as_typed"] = round(same_words(typed, plain(text)), 3)
    return scores
