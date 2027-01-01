"""Compares an agreement for sale with the eight protected clauses, by code first.

app/main.py and evals/check_agreements.py call it. For each clause it says matches, differs,
missing or not sure, and quotes the agreement and the law, each with its page. The rules are in
app/clause_rules.py. The model may read only the "not sure" clauses (app/read_clause.py).
"""

from concurrent.futures import ThreadPoolExecutor, wait

from app import llm, read_clause
from app.clause_rules import PARTS
from app.compare_clause import check_part, worst
from app.compare_lists import check_amenities, check_force_majeure
from app.hidden_text import UNSEEN, seen_pages, trust_only_seen
from app.law_words import clauses, protected_rules, sentences
from app.read_pdf import clean, headers
from data.get_docs import pdf_pages

# A page with less text than this is a scan or a picture, so a clause may be hidden there.
LEAST_LETTERS = 50
# The chat server has four slots.
WORKERS = 4
# The longest check in our tests took about a minute. After this time the result of code counts.
MODEL_SECONDS = 120


class NoText(ValueError):
    """No page has text to read, so every result would be a guess."""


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


def code_results(pages):
    """What code alone says about each clause, and the sentences that it read."""
    pieces = [{"text": headers(pages)}, *clauses(clean(pages))]
    all_sentences = sentences(pieces)
    found = {clause: check_clause(clause, pieces, all_sentences) for clause in protected_rules()}
    return found, all_sentences


def unread_pages(pages):
    return [n for n, text in clean(pages).items() if len(text.strip()) < LEAST_LETTERS]


def mind_unread(found, unread):
    """A clause may stand on a page without text, so it is not "missing". This comes after the
    model step, which judges the parts again and would lose it (review B1)."""
    for result in found.values():
        if result["label"] == "missing" and unread:
            reason = f"Not found, but page {unread[0]} has no text."
            result |= {"label": "not sure", "reason": reason}
    return found


def decide_not_sure(found, all_sentences, steps):
    """The one place where a model reads, and only the clauses that code calls "not sure". A clause
    with hidden text stays as it is, because the model gets only the text that can be seen."""
    clauses = [c for c, r in found.items() if r["label"] == "not sure" and r["reason"] != UNSEEN]

    def one(clause):
        rules = protected_rules()[clause]
        return read_clause.decide(found[clause], clause, rules, all_sentences, steps)

    pool = ThreadPoolExecutor(WORKERS)
    jobs = {clause: pool.submit(one, clause) for clause in clauses}
    in_time = wait(jobs.values(), timeout=MODEL_SECONDS).done
    pool.shutdown(wait=False, cancel_futures=True)
    late = [clause for clause, job in jobs.items() if job not in in_time]
    steps += [{"clause": c, "reply": None, "problem": read_clause.STOPPED} for c in late]
    return found | {clause: job.result() for clause, job in jobs.items() if job in in_time}


def check_pages(pages, use_model=False, steps=None, seen=None):
    """Return one result for each protected clause from the page texts of an agreement. `seen` has
    the texts without hidden words, when there are any (app/hidden_text.py). A list given as `steps`
    receives every reply of the model, for the tests in evals/."""
    unread = unread_pages(seen or pages)
    if len(unread) == len(pages):
        raise NoText
    results, all_sentences = code_results(pages)
    if seen:
        seen_results, all_sentences = code_results(seen)
        results = trust_only_seen(results, seen_results)
    # The name is checked here, so no caller can send a clause to a model that we did not measure.
    if use_model and llm.answer_model_is_on():
        results = decide_not_sure(results, all_sentences, [] if steps is None else steps)
    results = mind_unread(results, unread)
    rows = []
    for clause, found in results.items():
        rule = protected_rules()[clause][found.pop("row")]
        # Seen text first. Then hidden text, and at last the page headers that cleaning drops.
        places = (
            page_of(found["quote"], texts) for texts in (clean(seen or pages), clean(pages), pages)
        )
        row = {"clause": clause} | found | {"page": next(filter(None, places), None)}
        row |= {"rule": rule["rule"], "rule_quote": rule["quote"], "doc": rule["doc"]}
        rows.append(row | {"rule_page": int(rule["page"])})
    return rows


def check_agreement(file, use_model=False, steps=None):
    """Read the PDF with the simple text reader. Scans need the slow reader, which comes later."""
    return check_pages(pdf_pages(file), use_model, steps, seen_pages(file))
