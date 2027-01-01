"""Saves the links table of phase 10, and picks 30 random links to be checked by reading.

Run by hand: uv run python -m evals.make_links PIECES. PIECES is a file with the text of every piece
(id, doc, clause, page, text). It writes phase-10-links.json, and phase-10-links-to-check.json with the
words around each picked link. The verdicts are written by hand into phase-10-links-checked.csv.
"""

import random
import sys
from collections import Counter

from app.ask import searched_documents
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.links import make_links, sections_of, targets

LINKS = RESULTS / "phase-10-links.json"
SAMPLE = RESULTS / "phase-10-links-to-check.json"
CHECKED = 30
# Letters before and after the words of a link, enough to see which law is meant.
AROUND = 160


def searched_pieces(path):
    """The pieces that search may find: replaced documents are left out, as in the app."""
    docs = searched_documents()
    return [p for p in read_json(path) if p["doc"] in docs]


def around(text, words):
    text = " ".join(text.split())
    place = text.find(words)
    return text[max(0, place - AROUND) : place + len(words) + AROUND]


def sample(links, pieces):
    by_id, sections = {p["id"]: p for p in pieces}, sections_of(pieces)
    rows = []
    # A fixed seed, so nobody can pick easy links.
    for link in random.Random(10).sample(links, CHECKED):
        source = by_id[link["from"]]
        first = by_id[targets(link, pieces, sections)[0]]
        rows.append(
            link
            | {"from_doc": source["doc"], "page": source["page"]}
            | {"around": around(source["text"], link["words"])}
            | {"to_starts_with": " ".join(first["text"].split())[:AROUND]}
        )
    return rows


def main(path):
    pieces = searched_pieces(path)
    links = make_links(pieces)
    by_target = Counter(link["to_doc"] for link in links)
    write_json(LINKS, {"pieces": len(pieces), "links": len(links), "to": by_target, "rows": links})
    write_json(SAMPLE, sample(links, pieces))
    print(len(pieces), "pieces,", len(links), "links", dict(by_target))


if __name__ == "__main__":
    main(sys.argv[1])
