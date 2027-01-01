"""Cuts a text into sentences and lists the words that the official texts use for a rule.

app/check.py and app/compare_clause.py call it. A list of suspicious words missed many changes,
because a builder can take a right back in any words. So we turn it around: a word that the law
and the official form do not use for this rule is a reason to say "not sure".
"""

import csv
import re
from functools import cache

from app.amounts import UNITS, amounts, in_months, plain_numbers, same_kind
from app.cut import is_clause, structured_pieces
from app.doubt_words import SAME_WORDS
from data.get_docs import DATA, read_pages

# A full stop or a colon ends a sentence, but not in "No. B-12", "Rs. 5" or "sq. ft. Having".
# "1(g) The" and "(ii) The" begin a new item, with or without a full stop before them.
ITEM = r"(?:\d+\s?\.?\s?\(?[a-z]\)?|\([ivx]+\))\s+(?:\([ivx]+\)\s+)?[A-Z]"
SENTENCE = re.compile(
    rf"(?<=[.;:])(?<!\bNo\.)(?<!\bNos\.)(?<!\bRs\.)(?<!\bft\.)\s+(?=[A-Z])|\s+(?={ITEM})"
)
# Small words that nearly every Hinglish sentence has and English does not.
HINGLISH = (
    "ka|ke|ki|ko|se|hai|hain|nahi|nahin|mein|tak|sirf|ek|aur|ya|bhi|sab|koi|kisi|apni|apne|baad|"
    "pehle|bajay|agar|yeh|woh|hoga|hogi|karega|karegi|karna|karne|saal|mahine|din|sakta|sakte|sakti"
)
FORM, FORM_START = "order-60-2024", 17  # the model agreement starts on this page
PARKING_CLAUSE = {("order-54-2024", 3), ("order-54-2024", 4)}  # the clause that builders must copy


def clauses(pages):
    """One long clause must stay whole, so there is no size limit here as there is for search."""
    return structured_pieces("", pages, is_clause, most=float("inf"))


def sentences(pieces):
    """Each sentence with the one after it, because an exception often follows the rule.
    A new item such as "1(g)" is about something else, so it does not count as the next one."""
    found = []
    for piece in pieces:
        parts = SENTENCE.split(" ".join(piece["text"].split()))
        for text, after in zip(parts, parts[1:] + [""], strict=True):
            found.append({"text": text, "next": "" if re.match(ITEM, after) else after})
    return found


@cache
def protected_rules():
    """The rows of data/protected.csv for each clause, in the order of the file."""
    rules = {}
    with (DATA / "protected.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            rules.setdefault(row["clause"], []).append(row)
    return rules


@cache
def official_sentences():
    """The sentences of the model agreement and of every page that the protected rules cite."""
    cited = {(r["doc"], int(r["page"])) for rows in protected_rules().values() for r in rows}
    form = read_pages(DATA / "text" / f"{FORM}.txt")
    found = sentences(clauses({n: text for n, text in form.items() if n >= FORM_START}))
    for doc, page in sorted(cited | PARKING_CLAUSE):
        found += sentences(clauses({page: read_pages(DATA / "text" / f"{doc}.txt")[page]}))
    return found


def letters(text):
    return "".join(re.findall(r"[a-z0-9]", text.lower()))


@cache
def official_letters():
    return frozenset(letters(sentence["text"]) for sentence in official_sentences())


def is_official(text):
    """True for a sentence that the official texts have, letter by letter."""
    return letters(text) in official_letters()


def is_hinglish(text):
    """True with three different Hinglish words. One or two can be a name or a place."""
    return len(set(re.findall(rf"\b(?:{HINGLISH})\b", text.lower()))) >= 3


def is_about(sentence, part):
    text = sentence["text"]
    other = part.get("other")
    if other and re.search(other, text, re.IGNORECASE):
        return False
    # Most patterns are English verbs, so a sentence in Hinglish needs only the subject.
    if "subject" in part and is_hinglish(text):
        return bool(re.search(part["subject"], text, re.IGNORECASE))
    return all(re.search(find, text, re.IGNORECASE) for find in part["about"])


def words(sentence):
    text = plain_numbers(f"{sentence['text']} {sentence['next']}").lower()
    # Devanagari counts too: a Marathi line after a rule can take it back (review A9).
    return {word.rstrip("s") for word in re.findall(r"[a-z]{2,}|[ऀ-ॿ]+", text)}


def amounts_of(text):
    """Each amount once, years as months, so "sixty months" and "five years" are the same."""
    return {f"{value:g} {unit}" for value, unit in map(in_months, amounts(plain_numbers(text)))}


def new_words(sentence, part):
    """The words of a sentence that no official sentence about the same part has."""
    known = {word.rstrip("s") for word in [*SAME_WORDS.split(), *UNITS]}
    for official in official_sentences():
        if is_about(official, part):
            known |= words(official)
    return sorted(words(sentence) - known)


def new_amounts(sentence, part):
    """Amounts of another kind than the limit that no official sentence about the part has.
    "refund fifty per cent" has only known words (review A2). The limit's own kind is compared
    with the limit. Only the sentence itself counts: the next one is about something else."""
    known = set()
    for official in official_sentences():
        if is_about(official, part):
            known |= amounts_of(f"{official['text']} {official['next']}")
    kind = part["limit"][1][1] if "limit" in part else None
    found = amounts_of(sentence["text"]) - known
    return sorted(a for a in found if not kind or not same_kind(a.split()[1], kind))
