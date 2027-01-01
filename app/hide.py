"""Hides private details in a text before it goes into a log or a trace.

app/main.py puts hide_record() on its log. It hides names after usual labels, phone numbers, email
addresses, PAN, Aadhaar, voter card and passport numbers. Hiding too much costs nothing here. It
cannot find a name in free text, in small letters or in Marathi script, or an address. So the first
rule stays: never log the text of an agreement.
"""

import re
from traceback import format_tb

NAME = r"[A-Z][\w.']*(?:[ \t]+[A-Z][\w.']*){0,3}"
TITLE = r"(?i:\b(?:mr|mrs|ms|miss|shri|smt|kum|dr|messrs)\b\.?|\b[sdwc]/o\b|\b(?:son|daughter|wife) of\b)"
FIELD = r"(?i:\b(?:name|allottee|purchaser|buyer)\b[^:\n,]{0,40}:)"

# An email address goes first, because a part of it can look like a number.
PRIVATE = {
    "email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    "Aadhaar": r"(?<!\w)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\w)",
    "phone": r"(?<!\w)(?:\+?91[ -]?|0)?[6-9](?:[ -]?\d){9}(?!\w)|(?<!\w)0\d{2,4}[ -]\d{6,8}(?!\w)",
    "voter card or passport": r"\b(?:[A-Z]{3}|[A-Z])[ -]?\d{7}\b",
    "PAN": r"(?i:\b[a-z]{5}[ -]?\d{4}[ -]?[a-z]\b)",
}


def hide(text):
    for kind, find in PRIVATE.items():
        text = re.sub(find, f"[{kind} hidden]", text)
    text = re.sub(rf"({FIELD})[^\n,]+", r"\1 [name hidden]", text)
    return re.sub(rf"({TITLE})\s*{NAME}", r"\1 [name hidden]", text)


def hide_record(record):
    """A filter for a log: the message is built first, because a value can hold the detail."""
    record.msg, record.args = hide(record.getMessage()), None
    if record.exc_info and record.exc_info[0]:
        # The message of an error can hold any text, so only its kind and its place are kept.
        kind, _, places = record.exc_info
        record.msg += "\n" + "".join(format_tb(places)) + kind.__name__
        record.exc_info = record.exc_text = None
    return record
