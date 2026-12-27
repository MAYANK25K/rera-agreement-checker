"""The ways phase 6 changes a question before search, as plain functions: no model, no database.

The model texts were made once (private/phase-6-prep/texts.json). These functions turn them into
texts to embed, document lists to search in, and pools of exactly 50 pieces for the reranker.
The original question always searches too, so a bad rewrite costs some places and not everything.
"""

import re

from app.search import RERANK_POOL, join_lists

# The ways of the brief, once each, with the prompt as drafted (no second round of prompts).
METHODS = ["rewrite", "versions", "split", "step_back", "imagined_answer", "filters", "router"]
# The same pattern as evals/search_scores.py, with the number kept, so code can build the paper id.
NAMED = re.compile(r"\b(order|circular)\s*(?:no\.?\s*)?(\d+[A-Z]?)\s*/\s*(\d{4})", re.IGNORECASE)
TYPES = {"act": ("act-",), "rules": ("rules-",), "order": ("order-", "circular-"), "faq": ("faq-",)}
# How many pieces a paper named in the question adds from inside that paper.
NAMED_PIECES = 10


def search_texts(outputs):
    """Per method, the texts that need a vector: (text, "query") or (text, "document").
    A broken output (None) or a split into one part needs no search of its own."""
    o = outputs
    texts = {}
    if o.get("rewrite"):
        texts["rewrite"] = [(o["rewrite"]["question"], "query")]
    if o.get("versions"):
        texts["versions"] = [(o["versions"][k], "query") for k in ("law", "plain", "heading")]
    if o.get("split") and len(o["split"]["parts"]) > 1:
        texts["split"] = [(part, "query") for part in o["split"]["parts"]]
    if o.get("step_back"):
        texts["step_back"] = [(o["step_back"]["question"], "query")]
    if o.get("imagined_answer"):
        # The passage plays the role of a document, so it is embedded without the query line.
        texts["imagined_answer"] = [(o["imagined_answer"]["passage"], "document")]
    return texts


def join_cut(lists, k=RERANK_POOL):
    """Join lists of piece ids by place and keep the first k, so every way has the same pool size."""
    return join_lists(lists)[:k]


def take_turns(lists):
    """Best of part 1, best of part 2, second of part 1, and so on, each piece once.
    One reranker question for two needs would lift five pieces of one need; turns keep a place for each."""
    out = []
    for place in range(max(len(x) for x in lists)):
        for ranked in lists:
            if place < len(ranked) and ranked[place] not in out:
                out.append(ranked[place])
    return out


def filter_docs(form, docs, dates):
    """The documents the filter form allows, or None when the form is empty or broken.
    A paper without a date (faq-website) is kept, because a year filter would always drop it."""
    if not form or not (form["types"] or form["from_year"] or form["to_year"]):
        return None
    starts = tuple(s for t in form["types"] for s in TYPES[t]) or ("",)
    low, high = form["from_year"] or 0, form["to_year"] or 9999
    kept = []
    for doc in docs:
        year = int(dates[doc][:4]) if dates.get(doc) else None
        if doc.startswith(starts) and (year is None or low <= year <= high):
            kept.append(doc)
    return kept


def named_docs(question, docs):
    """Papers named like "Order 38/2022" or "Circular No. 36/2021" that we hold. Our ids pad the
    number to two digits (order-04-2017). A paper we do not hold gives nothing."""
    found = []
    for kind, number, year in NAMED.findall(question):
        doc = f"{kind.lower()}-{number.lower().zfill(2)}-{year}"
        if doc in docs and doc not in found:
            found.append(doc)
    return found
