"""Finds the few words of a clause that decide its result, such as "two years", and what it lacks.

app/marks.py marks these words on the visitor's page, and evals/demo_page.py names them for our own
test agreements. This only reads the reason of a result; it never changes a result.
"""

import re

from app.amounts import NUMBER, UNITS, plain_numbers
from app.clause_rules import PARTS

# The same pattern as in app/amounts.py, but without names, so it can be a part of a longer one.
PLAIN_NUMBER = re.sub(r"\?P<\w+>", "?:", NUMBER.pattern)
AMOUNT = re.compile(rf"(?:any )?{PLAIN_NUMBER}[\s-]*(?:{'|'.join(UNITS.values())})", re.IGNORECASE)
# "three months from the completion of the layout, cause ..." counts from "the completion of the
# layout".
START = (
    r"(?:days?|months?|years?)\s+(?:from|after|of)\s+(.{8,90}?)(?=[,.;]| cause | execute | shall )"
)
REST_OF_CAUSE = r"[^,.;]{0,45}(?=[,.;\s])"


def amount_words(quote, wanted):
    """ "2 years" stands in the agreement as "two years" or "2 (two) years"."""
    wanted = rf"(?<![\d.]){re.escape(wanted.removesuffix('s'))}"
    found = (match.group() for match in AMOUNT.finditer(quote))
    return next((words for words in found if re.search(wanted, plain_numbers(words))), "")


def words(row):
    """The words of the agreement that the reason is about, or "" when there are none. A small word
    such as "not" can stand there many times, and then we cannot tell which one is meant."""
    quote, reason = row["quote"] or "", row["reason"]
    if amount := re.match(r"It says (\S+ [\w%]+?)[,.]", reason):
        return amount_words(quote, amount[1]).strip(" .")
    if "opposite" in reason:
        finds = [part["wrong"] for part in PARTS.get(row["clause"], []) if "wrong" in part]
    elif "counted from something else" in reason:
        finds = [START]
    elif named := re.search(r'"(.+?)"', reason):
        rest = REST_OF_CAUSE if "not a reason" in reason else r"\b"
        finds = [rf"\b{re.escape(named[1])}{rest}"]
        if not rest.startswith("[") and len(re.findall(finds[0], quote, re.IGNORECASE)) > 1:
            return ""
    else:
        return ""
    found = (re.search(find, quote, re.IGNORECASE | re.DOTALL) for find in finds)
    match = next((match for match in found if match), None)
    if match is None:  # the word can stand in the next sentence, which is not in the quote
        return named[1] if '"' in reason else ""
    return " ".join((match[1] if match.re.groups and match[1] else match[0]).split())


def lacks(row):
    """The details that the rule asks for and that are not in the sentence."""
    if "asks for is not in it" not in row["reason"]:
        return []
    needed = [find for part in PARTS.get(row["clause"], []) for find in part.get("must", [])]
    return [f.split("|")[0] for f in needed if not re.search(f, row["quote"], re.IGNORECASE)]
