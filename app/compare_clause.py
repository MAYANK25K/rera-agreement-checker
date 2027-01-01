"""Judges the sentences of an agreement that belong to one part of a protected clause.

app/check.py calls check_part() for every row of the table in app/clause_rules.py. It compares
numbers, starting points and needed words. "matches" needs every check to pass; a doubt of any
kind gives "not sure", because calling a changed clause fine is the worst mistake.
"""

import re

from app.amounts import amounts, compare, in_months, plain_numbers, same_kind
from app.doubt_words import AT_MOST, DOUBT, OFFICIAL
from app.law_words import is_about, is_hinglish, is_official, new_amounts, new_words

# The label of a clause is the first of these that one of its parts has.
WORST_FIRST = ["differs", "missing", "not sure", "matches"]
NEVER = r"(?!)"
# "No claim for defects is allowed" cancels a rule without naming its number.
CANCEL = (
    r"notwithstanding|\bno (?:claim|right|liabilit|dut|notice)|\bwaive|\bgives? up\b|\bgiven up\b"
    r"|not (?:be )?(?:liable|responsible|bound|entitled|required)|without (?:any )?notice"
)
# Doubts about a number stay with code. app/read_clause.py does not ask the model about them.
NOT_READ = "A number could not be read."
MANY = "It has more than one amount, or the units cannot be compared exactly."
NOTE = "A mark behind the amount points to a note, and the note may change it."
OTHER_AMOUNT = "It has an amount that the official texts do not use for this rule."
UNREAD = r"\? ?(%|days|weeks|months|years)|(?:within|period of)[^.\d]{0,20}(day|month|year)"
# "2 to 5 years" is a range, and only its last number stands next to the unit (review A1).
UNREAD += r"|\d ?(?:to|or|and|-|–|/) ?\d+(?:\.\d+)? (?:%|days|weeks|months|years|defaults)"

# "any one of three instalments" is one, not three.
UNREAD += r"|\d of (?:the |these |any )?\d+ (?:consecutive )?(?:defaults|months|years|days)"
MARK = r"(?:\d|%|days?|weeks?|months?|years?)\s?\(?[*†‡]"


def has(find, text):
    return bool(re.search(find, text, re.IGNORECASE))


def say(amount):
    """The units are plural in our tables, so one year needs its own form."""
    value, unit = amount
    return f"{value} {unit.removesuffix('s') if value == 1 else unit}"


def fine(amount, limit):
    """ "2 months, as the rule" would say that the rule is two months, when it is three."""
    if in_months(amount) == in_months(limit):
        return f"It says {say(amount)}, as the rule."
    return f"It says {say(amount)}. The rule says {say(limit)}, so this is better for you."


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
    if results and has(MARK, text):
        return "not sure", NOTE
    if not results:
        doubt = "not sure", "It may cancel the rule in another clause."
        return doubt if has(CANCEL, text) and not is_official(text) else None
    if results != {"right"}:
        return "not sure", MANY
    value, unit = found[0]
    after = text[text.index(f"{value} {unit}") :]
    if has(part.get("wrong_start", NEVER), after):
        right_too = has(part["start"], after)
        return "not sure" if right_too else "differs", "The time is counted from something else."
    if not has(part.get("start", ""), after):
        return "not sure", "The amount is right, but its starting point is not clear."
    return "matches", fine(found[0], limit)


def judge(sentence, part):
    """Return (label, reason) for one sentence, or None when it does not settle this part."""
    text = plain_numbers(sentence["text"])
    if has(part.get("wrong", NEVER), text):
        return "differs", "It says the opposite of the rule."
    if not all(has(find, text) for find in part.get("must", [])):
        return "differs", "Something that the rule asks for is not in it."
    result = judge_amount(text, part) if "limit" in part else ("matches", "It says the same.")
    if (result is None or result[0] == "matches") and is_hinglish(text):
        return "not sure", "This sentence is in Hinglish, which code cannot compare with the rule."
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


def check_part(all_sentences, part, first):
    """Judge every sentence about this part. The worst one counts."""
    about = [sentence for sentence in all_sentences if is_about(sentence, part)]
    results = [(s, judge(s, part)) for s in about]
    results = [{"label": r[0], "quote": s["text"], "reason": r[1]} for s, r in results if r]
    if results:
        return worst(results)
    if part.get("optional"):
        return {"label": "matches", "quote": "", "reason": "The agreement does not do this."}
    if not first:
        label = "not sure"  # a lost detail may stand somewhere in other words
    else:
        label = part.get("silent", "missing") if about else "missing"
    quote = about[0]["text"] if about else ""
    return {"label": label, "quote": quote, "reason": "No sentence with this rule was found."}
