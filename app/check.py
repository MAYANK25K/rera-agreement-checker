"""Compares an agreement for sale with the eight protected clauses, by code first.

app/main.py and evals/check_agreements.py call it. For each clause it says matches, differs,
missing or not sure, and quotes the agreement and the law, each with its page. The rules are in
app/clause_rules.py. The model may read only the "not sure" clauses (app/read_clause.py).
"""

import re
from concurrent.futures import ThreadPoolExecutor

from app import llm, read_clause
from app.clause_rules import PARTS
from app.compare_clause import check_part, worst
from app.compare_lists import check_amenities, check_force_majeure
from app.law_words import clauses, protected_rules, sentences
from app.quotes import plain, quote_parts
from app.read_pdf import clean
from data.get_docs import pdf_pages

# A page with less text than this is a scan or a picture, so a clause may be hidden there.
LEAST_LETTERS = 50
# The chat server has four slots.
WORKERS = 4


class NoText(ValueError):
    """No page has text to read, so every result would be a guess."""


def page_of(quote, pages):
    """The page where a quote starts. A sentence can run over a page end, so we count letters.
    The quote check allows other capitals and "...", so the search uses its plain form (B4)."""
    wanted = next(iter(quote_parts(quote)), "")
    texts = {n: "".join(plain(text).split()) for n, text in pages.items()}
    place = "".join(texts.values()).find(wanted) if wanted else -1
    for n, text in texts.items():
        if 0 <= place < len(text):
            return n
        place -= len(text)
    return None


def check_clause(clause, pieces, all_sentences):
    if clause == "force majeure":
        return check_force_majeure(pieces) | {"row": 0}
    if clause == "amenities":
        return check_amenities(all_sentences, "\n".join(p["text"] for p in pieces)) | {"row": 0}
    parts = PARTS[clause]
    return worst([check_part(all_sentences, p, p is parts[0]) | {"row": p["row"]} for p in parts])


def code_results(pieces, all_sentences):
    """What code alone says about each clause."""
    return {clause: check_clause(clause, pieces, all_sentences) for clause in protected_rules()}


def mind_unread(found, unread):
    """A clause may stand on a page without text, so it is not "missing". This comes after the
    model step, which judges the parts again and would lose it (review B1)."""
    for result in found.values():
        if result["label"] == "missing" and unread:
            reason = f"Not found, but page {unread[0]} has no text."
            result |= {"label": "not sure", "reason": reason}
        elif result["label"] == "matches" and unread:
            # That page can be an addendum that changes the clause (review A11).
            result["reason"] += f" But page {unread[0]} has no text and was not read."
    return found


def decide_not_sure(found, all_sentences, steps):
    """The one place where a model reads, and only the clauses that code calls "not sure"."""
    clauses = [clause for clause, result in found.items() if result["label"] == "not sure"]

    def one(clause):
        rules = protected_rules()[clause]
        return read_clause.decide(found[clause], clause, rules, all_sentences, steps)

    with ThreadPoolExecutor(WORKERS) as pool:
        return found | dict(zip(clauses, pool.map(one, clauses), strict=True))


def check_pages(pages, use_model=False, steps=None):
    """Return one result for each protected clause from the page texts of an agreement.
    A list given as `steps` receives every reply of the model, for the tests in evals/."""
    # A lone half of a letter pair cannot be sent as UTF-8, so the answer would fail (review B5).
    pages = clean({n: re.sub("[\ud800-\udfff]", "", text) for n, text in pages.items()})
    unread = [n for n, text in pages.items() if len(text.strip()) < LEAST_LETTERS]
    if len(unread) == len(pages):
        raise NoText
    pieces = clauses(pages)
    all_sentences = sentences(pieces)
    results = code_results(pieces, all_sentences)
    # The name is checked here, so no caller can send a clause to a model that we did not measure.
    if use_model and llm.answer_model_is_on():
        results = decide_not_sure(results, all_sentences, [] if steps is None else steps)
    results = mind_unread(results, unread)
    # The pieces were cleaned twice (here and in app/cut.py), so the pages are too, or a quote
    # that runs over a removed "Page 3 of 41" line is not found (review B4).
    twice = clean(pages)
    rows = []
    for clause, found in results.items():
        rule = protected_rules()[clause][found.pop("row")]
        row = {"clause": clause} | found | {"page": page_of(found["quote"], twice)}
        row |= {"rule": rule["rule"], "rule_quote": rule["quote"], "doc": rule["doc"]}
        rows.append(row | {"rule_page": int(rule["page"])})
    return rows


def check_agreement(file, use_model=False, steps=None):
    """Read the PDF with the simple text reader. Scans need the slow reader, which comes later."""
    return check_pages(pdf_pages(file), use_model, steps)
