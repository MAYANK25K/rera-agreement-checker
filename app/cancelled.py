"""Finds a sentence that cancels another clause by its number: "Clause 7.4 shall not apply."

app/check.py calls it. Such a sentence does not say what it is about, so the rules of the eight
clauses never see it. A clause without any number could be the cancelled one, so it counts.
"""

import re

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
START = "Another sentence says that clause"
REASON = START + " {} does not apply."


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


def doubt_cancelled(results, pieces):
    """Turn "matches" into "not sure" when its clause is cancelled. Clause 7 also cancels 7.4."""
    text = " ".join(" ".join(piece["text"].split()) for piece in pieces)
    cancelled = [match["number"] or match["other"] for match in CANCELLED.finditer(text)]
    for found in results.values() if cancelled else ():
        own = own_number(found["quote"], pieces)
        for number in cancelled if found["label"] == "matches" and found["quote"] else ():
            if not own or f"{own}.".startswith(f"{number}."):
                found |= {"label": "not sure", "reason": REASON.format(number)}
    return results
