"""Compares an agreement for sale with the eight protected clauses, by code and without a model.

evals/check_agreements.py calls it now, and the web page will. For each clause it says matches,
differs, missing or not sure, and quotes the agreement and the law, each with its page.
The rules are in app/clause_rules.py.
"""

from app.clause_rules import PARTS
from app.compare_clause import check_part, worst
from app.compare_lists import check_amenities, check_force_majeure
from app.law_words import clauses, protected_rules, sentences
from app.read_pdf import clean
from data.get_docs import pdf_pages

# A page with less text than this is a scan or a picture, so a clause may be hidden there.
LEAST_LETTERS = 50


def page_of(quote, pages):
    """The page where a quote starts. A sentence can run over a page end, so we count letters."""
    wanted = "".join(quote.split())
    texts = {n: "".join(text.split()) for n, text in pages.items()}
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


def decide_not_sure(row):
    """The one place where a model can later read a "not sure" clause. Now nothing changes."""
    return row


def check_pages(pages):
    """Return one result for each protected clause from the page texts of an agreement."""
    pages = clean(pages)
    pieces = clauses(pages)
    all_sentences = sentences(pieces)
    unread = [n for n, text in pages.items() if len(text.strip()) < LEAST_LETTERS]
    rows = []
    for clause, rules in protected_rules().items():
        found = check_clause(clause, pieces, all_sentences)
        if found["label"] == "missing" and unread:
            found |= {
                "label": "not sure",
                "reason": f"Not found, but page {unread[0]} has no text.",
            }
        rule = rules[found.pop("row")]
        row = {"clause": clause} | found | {"page": page_of(found["quote"], pages)}
        row |= {"rule": rule["rule"], "rule_quote": rule["quote"], "doc": rule["doc"]}
        row["rule_page"] = int(rule["page"])
        rows.append(decide_not_sure(row) if row["label"] == "not sure" else row)
    return rows


def check_agreement(file):
    """Read the PDF with the simple text reader. Scans need the slow reader, which comes later."""
    return check_pages(pdf_pages(file))
