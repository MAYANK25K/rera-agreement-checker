"""Finds sentences that change a clause from outside: a definition, or an annexure that goes first.

app/check.py calls it after the eight clauses are judged. Such a sentence names no clause number. Only
two kinds are found here: '"Year" means three months', and "this Annexure prevails over the
Agreement". Code cannot judge every other sentence of an agreement.
"""

import re

from app.law_words import is_official, sentences

# The defined word, and the clauses that it can change.
WORDS = {
    r"years?": ["defects"],
    r"months?": ["society", "conveyance"],
    r"days?": ["carpet area", "missed payments"],
    r"(?:structural )?defects?": ["defects"],
    r"handing over|possession": ["defects"],
    r"occupancy certificate": ["conveyance"],
    r"defaults?": ["missed payments"],
}
MEANS = r"\b(?:{})\b[\"'”’)]*\s+(?:shall\s+)?(?:means?|includes? only|refers? to)\b"
# "The Act prevails" is no doubt, so the sentence must put something above this agreement.
ABOVE = re.compile(
    r"\bprevails?\b[^.;]{0,40}\b(?:over|against)\b[^.;]{0,40}\b(?:agreement|clauses?)\b"
    r"|\b(?:in (?:place|lieu) of|supersedes?|overrides?)\b[^.;]{0,30}\b(?:this agreement|clauses?)\b",
    re.IGNORECASE,
)
LAW = re.compile(r"\b(?:act|rules|regulations|law)\b", re.IGNORECASE)
DEFINED = "Another sentence gives a word of this clause its own meaning."
FIRST = "Another sentence puts a different text above the clauses of this agreement."


def touched(sentence):
    """The clauses that a sentence can change, with the reason. None stands for all of them."""
    if ABOVE.search(sentence) and not LAW.search(sentence):
        return None, FIRST
    found = [
        c
        for w, cs in WORDS.items()
        if re.search(MEANS.format(w), sentence, re.IGNORECASE)
        for c in cs
    ]
    return found, DEFINED


def doubt_side_rules(results, pieces):
    for sentence in {sentence["text"] for sentence in sentences(pieces)}:
        clauses, reason = touched(sentence)
        if clauses == [] or is_official(sentence):
            continue
        for clause in results if clauses is None else clauses:
            if results[clause]["label"] == "matches" and clause != "amenities":
                results[clause] |= {"label": "not sure", "reason": reason}
    return results
