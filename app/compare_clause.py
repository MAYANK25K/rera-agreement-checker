"""Judges the sentences of an agreement that belong to one part of a protected clause.

app/check.py calls check_part() for every row of the table in app/clause_rules.py. It compares
numbers, starting points and needed words. "matches" needs every check to pass; a doubt of any
kind gives "not sure", because calling a changed clause fine is the worst mistake.
"""

import re

from app.amounts import amounts, compare, plain_numbers, same_kind
from app.clause_rules import AT_MOST, DOUBT, OFFICIAL
from app.law_words import is_about, new_amounts, new_words

# The label of a clause is the first of these that one of its parts has.
WORST_FIRST = ["differs", "missing", "not sure", "matches"]
NEVER = r"(?!)"
# Doubts about a number stay with code. app/read_clause.py does not ask the model about them.
NOT_READ = "A number could not be read."
MANY = "It has more than one amount, or the units cannot be compared exactly."
OTHER_AMOUNT = "It has an amount that the official texts do not use for this rule."
UNREAD = r"\? ?(%|days|weeks|months|years)|(?:within|period of)[^.\d]{0,20}(day|month|year)"
# "2 to 5 years" is a range, and only its last number stands next to the unit (review A1).
UNREAD += r"|\d ?(?:to|or|and|-|–|/) ?\d+(?:\.\d+)? (?:%|days|weeks|months|years|defaults)"


def has(find, text):
    return bool(re.search(find, text, re.IGNORECASE))


def say(amount):
    """The units are plural in our tables, so one year needs its own form."""
    value, unit = amount
    return f"{value} {unit.removesuffix('s') if value == 1 else unit}"


def judge_amount(text, part):
    """Compare the amounts of a sentence with the limit. Return None when it has no amount."""
    side, limit = part["limit"]
    text = re.sub(part.get("skip", NEVER), "", text, flags=re.IGNORECASE)
    found = [a for a in amounts(text) if same_kind(a[1], limit[1])]
    results = {compare(amount, side, limit) for amount in found}
    if results == {"wrong"}:
        return "differs", f"It says {say(found[0])}, the rule {say(limit)}."
    if has(UNREAD, text):
        return "not sure", NOT_READ
    if not results:
        # "Notwithstanding clause 7.4 ..." can cancel a rule without naming its number.
        doubt = "not sure", "It may cancel the rule in another clause."
        return doubt if has("notwithstanding", text) else None
    if results != {"right"}:
        return "not sure", MANY
    value, unit = found[0]
    after = text[text.index(f"{value} {unit}") :]
    if has(part.get("wrong_start", NEVER), after):
        right_too = has(part["start"], after)
        return "not sure" if right_too else "differs", "The time is counted from something else."
    if not has(part.get("start", ""), after):
        return "not sure", "The amount is right, but its starting point is not clear."
    return "matches", f"It says {say(found[0])}, as the rule."


def judge(sentence, part):
    """Return (label, reason) for one sentence, or None when it does not settle this part."""
    text = plain_numbers(sentence["text"])
    if has(part.get("wrong", NEVER), text):
        return "differs", "It says the opposite of the rule."
    if not all(has(find, text) for find in part.get("must", [])):
        return "differs", "Something that the rule asks for is not in it."
    result = judge_amount(text, part) if "limit" in part else ("matches", "It says the same.")
    if result is None or result[0] != "matches":
        return result
    if not all(has(find, text) for find in part.get("needs", [])):
        return "not sure", "A part of the rule was not found in this sentence."
    at_most = "limit" in part and part["limit"][0] == "most"
    harmless = OFFICIAL + (AT_MOST if at_most else "")
    both = re.sub(harmless, "", f"{sentence['text']} {sentence['next']}", flags=re.IGNORECASE)
    if new_amounts(sentence, part):
        return "not sure", OTHER_AMOUNT
    if word := re.search(DOUBT, both, re.IGNORECASE):
        return "not sure", f'The words "{word.group().strip()}" may change the rule.'
    if new := new_words(sentence, part):
        return "not sure", f"The official texts do not use these words: {', '.join(new[:5])}."
    return result


def worst(results):
    return min(results, key=lambda result: WORST_FIRST.index(result["label"]))


def cancelled(quote, all_sentences):
    """A sentence elsewhere that says the clause of this quote does not apply (review A10)."""
    number = re.match(r"\s*(\d+(?:\.\d+)+|\d+)\b", quote)
    if not number:
        return None
    n = re.escape(number.group(1))
    find = rf"(?:clause|article)\s*{n}\b[^.]{{0,80}}\b(?:not apply|exclud)|notwithstanding[^.]{{0,60}}\b{n}\b"
    return next((s["text"] for s in all_sentences if has(find, s["text"])), None)


def check_part(all_sentences, part, first):
    """Judge every sentence about this part. The worst one counts."""
    about = [sentence for sentence in all_sentences if is_about(sentence, part)]
    results = [(s, judge(s, part)) for s in about]
    results = [{"label": r[0], "quote": s["text"], "reason": r[1]} for s, r in results if r]
    if results:
        found = worst(results)
        if found["label"] == "matches" and (other := cancelled(found["quote"], all_sentences)):
            return {"label": "not sure", "quote": other, "reason": "It may cancel this clause."}
        return found
    if part.get("optional"):
        return {"label": "matches", "quote": "", "reason": "The agreement does not do this."}
    if not first:
        label = "not sure"  # a lost detail may stand somewhere in other words
    else:
        label = part.get("silent", "missing") if about else "missing"
    quote = about[0]["text"] if about else ""
    return {"label": label, "quote": quote, "reason": "No sentence with this rule was found."}
