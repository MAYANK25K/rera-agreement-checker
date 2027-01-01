"""Finds a sentence that cancels another clause by its number: "Clause 7.4 shall not apply."

app/check.py calls it. Such a sentence does not say what it is about, so the rules of the eight
clauses never see it. A clause without any number could be the cancelled one, so it counts.
"""

import re

from app.law_words import is_official, sentences

CANCELLED = re.compile(
    r"(?:\b(?:clauses?|articles?|paragraphs?|sections?)\s+(?P<number>\d+(?:\.\d+)*)(?![\d.]*\d)"
    # "Section 7 of the Easements Act" and "a delay of 7 days" are no clauses of this agreement.
    r"(?!(?:\s*\(\w+\))*\s+of\s+(?:the\s+)?(?:(?!agreement)[\w()]+\s+){0,6}?Act\b)[^.;]{0,80}?"
    r"\b(?:(?:not|never)\s+(?:be\s+)?(?:apply|applicable|binding|valid|have)|exclude[ds]?"
    r"|(?:is|are|stands?|be|been)\s+(?:hereby\s+)?(?:deleted|omitted|removed|cancelled|void|waived)"
    r"|no\s+(?:effect|force))|notwithstanding[^.]{0,60}?\b(?P<other>\d+(?:\.\d+)*)(?![\d.]*\d)"
    r"(?!\s*(?:%|per\s?cent|days?|weeks?|months?|years?|defaults?|lakh|crore)))\b",
    re.IGNORECASE,
)
NAMED = (
    r"\b(?:clauses?|cl\.?|articles?|para\w*)\s*(?:no\.?\s*)?(?:\d[\d.]*\s*(?:,|and|or|&|to)\s*)*"
)
START = "Another sentence"
REASON = START + " says that clause {} does not apply."
ABOUT = START + " speaks about clause {}, and we cannot tell what it changes."


def own_number(quote, pieces):
    """The number of the clause that holds a quote: the last one at a line start before its end."""
    wanted = " ".join(quote.split())
    for piece in pieces:
        before, found, _ = " ".join(piece["text"].split()).partition(wanted)
        if found:
            length = len(f"{before}{found}".split())
            words = re.findall(r"^\s*(\d+(?:\.\d+)*)|(\S+)", piece["text"], re.MULTILINE)
            numbers = [number for number, _ in words[:length] if number]
            return numbers[-1] if numbers else None
    return None


def cancels(own, sentence):
    """The number in a cancelling sentence that hits this clause. Clause 7 also cancels 7.4."""
    for match in CANCELLED.finditer(sentence):
        number = match["number"] or match["other"]
        if not own or f"{own}.".startswith(f"{number}."):
            return number
    return None


def speaks_about(own, sentence):
    """True when a sentence of the builder names this clause. We cannot know what it does to it, for
    example "Clause 7.4 is replaced". "Without prejudice to clause 7.4" leaves the clause as it is."""
    named = rf"{NAMED}{re.escape(own)}(?![\d.]*\d)"
    harmless = re.search("without prejudice", sentence, re.IGNORECASE) or is_official(sentence)
    return bool(re.search(named, sentence, re.IGNORECASE)) and not harmless


def doubt_cancelled(results, pieces):
    """Turn "matches" into "not sure" when another sentence cancels its clause or speaks about it."""
    texts = [sentence["text"] for sentence in sentences(pieces)]
    for found in results.values():
        if found["label"] != "matches" or not found["quote"]:
            continue
        own, others = own_number(found["quote"], pieces), set(texts) - {found["quote"]}
        number = next(filter(None, (cancels(own, text) for text in texts)), None)
        if number:
            found |= {"label": "not sure", "reason": REASON.format(number)}
        elif own and any(speaks_about(own, text) for text in others):
            found |= {"label": "not sure", "reason": ABOUT.format(own)}
    return results
