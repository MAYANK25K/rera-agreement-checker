"""Sets the limits of the model step: what it may read, and when it may say "matches".

app/read_clause.py calls it. Code compares every number, starting point and needed word itself. Only
when all of them are right can the model say that the other words change nothing, because "matches"
for a changed clause is the worst mistake.
"""

import re

from app.amounts import amounts, compare, plain_numbers, same_kind
from app.clause_rules import PARTS
from app.compare_clause import MANY, NEVER, NOT_READ, UNREAD, has, judge
from app.law_words import is_about, official_sentences

# About 4,500 tokens. With the rules, a second try and two replies it fits into 8,192.
MOST_LETTERS = 16000
# Passages that name the subject can hold a detail that the sentence with the rule leaves out.
SUBJECT = {
    "society": r"society|association",
    "conveyance": r"convey",
    "defects": r"defect",
    "carpet area": r"carpet area",
    "missed payments": r"terminat|cancel",
    "parking": r"parking|garage",
}
# The official form says this and the law does not (docs/decisions.md, phase 1). Our documents do
# not settle which one counts, so the model may not settle it either.
OPEN_POINT = {
    "conveyance": r"months (?:of|from)(?: the)?(?: date of)?(?: the)? registration of the society"
}


def stays_with_code(clause, doubt, texts):
    """True for a doubt about a number, and where the law and the official form disagree."""
    return doubt in (NOT_READ, MANY) or has(OPEN_POINT.get(clause, NEVER), " ".join(texts))


def official_words(part):
    """The shortest sentence of the official texts that code itself calls "matches". Without it the
    model compared with the Act alone, and called the words of the official form a change."""
    if not part.keys() & {"limit", "needs", "must"}:
        return ""  # code has nothing to compare there, so its "matches" says too little
    about = [s for s in official_sentences() if is_about(s, part)]
    good = [s["text"] for s in about if (judge(s, part) or [""])[0] == "matches"]
    return min(good, key=len, default="")


def number_is_right(text, part):
    """True or False for the amounts of one sentence, None when it has none to compare."""
    side, limit = part["limit"]
    text = re.sub(part.get("skip", NEVER), "", text, flags=re.IGNORECASE)
    found = [a for a in amounts(text) if same_kind(a[1], limit[1])]
    if has(UNREAD, text) or (not found and has("notwithstanding", text)):
        return False
    if not found:
        return None
    if any(compare(amount, side, limit) != "right" for amount in found):
        return False
    return has(part.get("start", ""), text) and not has(part.get("wrong_start", NEVER), text)


def code_saw_the_rule(about, part):
    """True when code found all that it can compare itself. Only then "matches" is possible."""
    texts = [plain_numbers(s["text"]) for s in about]
    if "limit" in part:
        numbers = {number_is_right(text, part) for text in texts}
        if False in numbers or True not in numbers:
            return False
    whole = " ".join(texts + [plain_numbers(s["next"]) for s in about])
    return bool(about) and all(
        has(w, whole) for w in [*part.get("needs", []), *part.get("must", [])]
    )


def may_match(clause):
    """Parking has no number for code to compare, so nothing would stop a wrong "matches" there:
    once the model overlooked that the buyer gives up every dispute about the space."""
    return "limit" in PARTS[clause][0]


def passages(all_sentences, part, clause):
    """The sentences that code judged, and more on the subject while there is room. Two empty lists
    when the judged ones do not all fit, because an exception could be in the one left out."""
    about = [s for s in all_sentences if is_about(s, part)]
    room = MOST_LETTERS - sum(len(s["text"] + s["next"]) for s in about)
    if room < 0:
        return [], []
    more = [s for s in all_sentences if s not in about and has(SUBJECT[clause], s["text"])]
    finds = [*part["about"], *part.get("needs", []), *part.get("must", [])]
    more.sort(key=lambda s: -sum(has(find, s["text"]) for find in finds))
    kept = []
    for sentence in more:
        room -= len(sentence["text"] + sentence["next"])
        if room < 0:
            break
        kept.append(sentence)
    return about, kept
