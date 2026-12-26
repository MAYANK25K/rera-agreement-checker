"""Cuts page text into pieces for search.

evals/run.py calls it for starting point B. This is the simplest cut on purpose:
a new piece every 1,000 letters, without looking at clauses. Phase 3 measures better cuts.
"""

SIZE = 1000


def fixed_pieces(doc, pages, size=SIZE):
    """Cut each page into pieces of `size` letters. A piece never runs over two pages,
    so each one keeps a page number for its quote."""
    pieces = []
    for page, text in pages.items():
        for start in range(0, len(text), size):
            pieces.append({"doc": doc, "page": page, "text": text[start : start + size]})
    return pieces
