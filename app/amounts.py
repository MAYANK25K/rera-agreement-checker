"""Reads numbers with their units from the words of a clause, and compares them with a limit.

app/check.py calls it. Agreements write the same period as "three (3) months", "3 months" or
"three months", so we first write every number one way. A number that contradicts itself
becomes "?" and is never guessed, because a wrong guess could hide a changed clause.
"""

import re

ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen"
)
TENS = "twenty thirty forty fifty sixty seventy eighty ninety"
VALUE = {w: n for n, w in enumerate(ONES.split())} | {
    w: 20 + 10 * n for n, w in enumerate(TENS.split())
}
WORD = "(?:" + "|".join(sorted([*VALUE, "hundred"], key=len, reverse=True)) + ")"
WORDS = rf"\b{WORD}(?:(?:[\s-]+|\s+and\s+){WORD})*\b"
# "three (3)", "Three [3%]", "3 (three": the second number must say the same as the first.
NUMBER = re.compile(
    rf"(?P<first>{WORDS}|\d+(?:\.\d+)?)(?:\s*[(\[]\s*(?P<again>{WORDS}|\d+)\s*%?\s*[)\]]?)?",
    re.IGNORECASE,
)
# "working days" is not here on purpose: 30 working days are longer than 30 days.
UNITS = {
    "%": r"%|per\s?cent(?:age)?\b\.?",
    "days": r"(?:calendar\s+)?days?\b",
    "weeks": r"weeks?\b",
    "months": r"(?:calendar\s+)?months?\b",
    "years": r"(?:years?|yrs?)\b",
    "defaults": r"(?:(?:consecutive|successive|missed)\s+)?(?:defaults?|instal?lments?)\b",
}
TIME = {"days", "weeks", "months", "years"}


def words_to_number(text):
    """ "one hundred and twenty" is 120. Return None for words that make no number."""
    total, last = 0, 1000
    for word in re.findall(r"[a-z]+", text.lower().replace(" and ", " ")):
        if word == "hundred":
            total, last = max(total, 1) * 100, 100
            continue
        value = VALUE[word]
        # After fifty only one to nine may follow, so "five two" is not a number.
        if value >= last or (last < 100 and (last < 20 or value > 9)):
            return None
        total, last = total + value, value
    return total


def to_number(text):
    if text[0].isdigit():
        return float(text) if "." in text else int(text)
    return words_to_number(text)


def one_way(match):
    first = to_number(match["first"])
    again = to_number(match["again"]) if match["again"] else first
    return "? " if first is None or first != again else f"{first} "


def plain_numbers(text):
    """Write every number in digits and every unit in one way: "3 months", "51 %"."""
    # The line of a blank sticks to the next word, as in "Nos____admeasuring".
    text = NUMBER.sub(one_way, " ".join(text.replace("_", " ").split()))
    for unit, find in UNITS.items():
        text = re.sub(rf"(?<=[\d?])[\s-]*(?:{find})", f" {unit}", text, flags=re.IGNORECASE)
    return re.sub(r" +", " ", text)


def amounts(text):
    """Return (number, unit) for each amount in a text from plain_numbers()."""
    found = re.findall(rf"(\d+(?:\.\d+)?) ({'|'.join(UNITS)})", text)
    return [(float(n) if "." in n else int(n), unit) for n, unit in found]


def in_months(amount):
    """Sixty months and five years are exactly the same, so years become months."""
    value, unit = amount
    return (value * 12, "months") if unit == "years" else amount


def in_days(amount):
    """The fewest and the most days. Three months are 89 to 92 days, so we keep a range."""
    value, unit = amount
    fewest, most = {"days": (1, 1), "weeks": (7, 7), "months": (29.5, 31)}[unit]
    return value * fewest, value * most


def same_kind(unit, other):
    return unit == other or {unit, other} <= TIME


def compare(amount, side, limit):
    """Return right, wrong or unclear. side "most" means that the limit is the highest value."""
    amount, limit = in_months(amount), in_months(limit)
    if amount[1] == limit[1]:
        ranges = (amount[0], amount[0]), (limit[0], limit[0])
    else:
        ranges = in_days(amount), in_days(limit)
    (low, high), (limit_low, limit_high) = ranges
    if side == "least":
        low, high, limit_low, limit_high = -high, -low, -limit_high, -limit_low
    if high <= limit_low:
        return "right"
    return "wrong" if low > limit_high else "unclear"
