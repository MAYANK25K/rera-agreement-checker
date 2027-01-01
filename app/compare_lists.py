"""Checks the two protected clauses that are lists: force majeure and the amenities.

app/check.py calls it. The law gives a closed list of reasons for delay, so any other word in
that clause is a doubt. The amenities must be listed in the Second Schedule, each table with
size and handover date. No number is compared here, so these two do not fit the common table.
"""

import re

from app.compare_clause import has, worst

# Force majeure is a closed list: any other cause gives the builder more time than the law.
DELAY = r"extension of time|force majeure"
DELAY_CAUSE = r"on account of|due to|because of|by reason of|\bmeans?\b"
LAW_CAUSES = r"war|flood|drought|fire|cyclone|earthquake|calamity caused by nature|natural calamity"
NEUTRAL_WORDS = (
    "a an and or any other the of in to by from for on this that as is i ii iii iv case affecting "
    "regular development real estate project specific stay injunction order relating court law "
    "tribunal competent statutory authority war flood drought fire cyclone earthquake calamity "
    "caused nature natural another where it affects"
)
MORE_CAUSES = (
    r"labou?r|strike|shortage|material|market|financ|fund|pandemic|epidemic|lockdown|approval"
    r"|permission|contractor|beyond .{0,20}control|grace"
)
# A sentence that excuses a delay or moves the date, with a cause after it.
OTHER_DELAY = (
    r"[^.]*\b(?:delay|extended|extension)\b[^.]*"
    r"\b(?:caused by|due to|on account of|because of|by reason of)\b[^.]*"
)

SCHEDULE = r"^\W*second schedule\b(.*?)(?=^\W*(?:third schedule|annexure|signed and delivered)|\Z)"
# The schedule has tables with the headings "A.)", "B.)" and so on.
TABLE = r"^(?=[A-Z]\s?\.?\s?\))"
# Order 57/2024 makes this clause non-negotiable, so a right to change the list breaks it.
AMENITY_CHANGE = (
    r"\b(?:may|can|entitled to|right to)\b[^.]{0,60}"
    r"\b(?:change|alter|modify|vary|substitute|replace|reduce|delete|withdraw|cancel)\b"
)
AMENITY_VAGUE = (
    r"\b(?:tentative|indicative|approximate|subject to change)"
    # Other words for taking the promise back (review A8).
    r"|not (?:be )?(?:bound|obliged)|\bomit\b|discretion|decided[^.]{0,40}\blater\b"
)
# The words that the official form has between the heading and the first table.
INTRO_WORDS = (
    "above referred to here set out the nature extent and description of common area facilitie "
    "amenitie"
)
KINDS = {"common areas": r"common areas?", "amenities": r"amenit|facilit"}


def result(label, quote, reason):
    return {"label": label, "quote": quote, "reason": reason}


def judge_causes(quote, causes, before=""):
    """The causes may only use the words of the law. `before` is the text between "extension of
    time" and "on account of": a cause can stand there too (review A6)."""
    more = re.search(MORE_CAUSES, causes, re.IGNORECASE)
    if more := more or re.search(MORE_CAUSES, before, re.IGNORECASE):
        return result("differs", quote, f'"{more.group()}" is not a reason in the law.')
    words = {word.rstrip("s") for word in re.findall(r"[a-z]+", causes.lower())}
    extra = words - {word.rstrip("s") for word in NEUTRAL_WORDS.split()}
    # The law leaves out time only for a stay or an injunction, not for every order or authority.
    any_order = words & {"order", "authority"} and not words & {"stay", "injunction"}
    # "any other calamity caused by nature" is the law; "any other case" is any reason at all.
    any_other = re.search(r"any other (?!calamit|natur)", causes, re.IGNORECASE)
    if extra or any_order or any_other or not has(LAW_CAUSES, causes):
        return result("not sure", quote, "The reasons for delay are not only those of the law.")
    return result("matches", quote, "It names only the reasons of the law.")


def other_delays(text):
    """A sentence in another clause can excuse a delay for more reasons (review A6)."""
    for sentence in re.findall(OTHER_DELAY, text, re.IGNORECASE):
        if more := re.search(MORE_CAUSES, sentence, re.IGNORECASE):
            yield result(
                "differs", sentence.strip(), f'"{more.group()}" is not a reason in the law.'
            )


def check_force_majeure(pieces):
    results = []
    for piece in pieces:
        text = " ".join(piece["text"].split())
        if delay := re.search(DELAY, text, re.IGNORECASE):
            rest = text[delay.end() :]
            cause = re.search(DELAY_CAUSE, rest, re.IGNORECASE)
            causes, before = (rest[cause.end() :], rest[: cause.start()]) if cause else (rest, "")
            results.append(judge_causes(text[delay.start() :], causes, before))
        else:
            results += other_delays(text)
    return worst(results) if results else result("missing", "", "No clause on delay was found.")


def judge_table(table):
    """Order 57/2024 asks for the size and the handover date of each amenity."""
    quote = " ".join(table.split())
    if has(r"size|area of", quote) and has(r"hand(?:ing|ed)?\s?over", quote) and has("date", quote):
        return result("matches", quote, "It lists size and handover date.")
    return result("differs", quote, "The size or the handover date is not in the list.")


def list_changes(texts):
    """Find sentences that take the promise of the list back."""
    results = []
    for text in texts:
        if has(AMENITY_CHANGE, text):
            results.append(result("differs", text, "The builder may change the list."))
        elif has(AMENITY_VAGUE, text):
            results.append(result("not sure", text, "The list may not be a firm promise."))
    return results


def check_amenities(all_sentences, text):
    schedules = re.findall(SCHEDULE, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
    schedule = max(schedules, key=len, default="")
    intro, *tables = re.split(TABLE, schedule, flags=re.MULTILINE)
    results = []
    for name, find in KINDS.items():
        # Only the heading says what a table is about; notes below a table name all of them.
        about = [table for table in tables if has(find, " ".join(table.split())[:60])]
        results += [judge_table(table) for table in about]
        if not about and tables:
            results.append(result("not sure", "", f"No table for the {name} was found."))
    if not results:
        return result("missing", "", "The Second Schedule has no list of the amenities.")
    if {w.rstrip("s") for w in re.findall("[a-z]+", intro.lower())} - set(INTRO_WORDS.split()):
        quote = " ".join(intro.split())
        results.append(result("not sure", quote, "The words before the list may change it."))
    texts = [s["text"] for s in all_sentences if has("|".join(KINDS.values()), s["text"])]
    return worst(results + list_changes([*texts, " ".join(schedule.split())]))
