"""Writes broken words of an agreement as plain words, so that the rules can find them.

app/check.py calls it before anything else. "défects", "d e f e c t s", "de-fects" at a line end and
"defеcts" with a Russian letter look normal to a person. The official documents do not pass here.
Two parts are joined only when together they are a word of the official texts.
"""

import re
import unicodedata
from functools import cache

from app.law_words import official_sentences
from app.read_pdf import is_broken_font

# Letters of other scripts that look the same as ours: Russian first, then Greek.
LOOK_ALIKE = str.maketrans(
    "асеорхуіјѕАВЕКМНОРСТХУІЈЅοαινρυΑΒΕΗΙΚΜΝΟΡΤΧΥΖ", "aceopxyijsABEKMHOPCTXYIJSoaivpuABEHIKMNOPTXYZ"
)
# A soft hyphen, letters without width, and a lone half of a letter pair. Such a half cannot be
# sent as UTF-8, so the answer would fail (review B5).
NO_WIDTH = re.compile("[\u00ad\u200b\u2060\ufeff\ud800-\udfff]")
ACCENTS = re.compile("[\u0300-\u036f]")
SPACED = re.compile(r"(?<!\w)(?:[A-Za-z] ){3,}[A-Za-z](?!\w)")
TWO_PARTS = re.compile(r"(?<![\w-])([A-Za-z]{2,})(?:-\s?| )(?=([A-Za-z]{2,})(?![\w-]))")


@cache
def known():
    """Every word of the official texts about the protected clauses, in small letters."""
    text = " ".join(sentence["text"] for sentence in official_sentences())
    return frozenset(re.findall(r"[a-z]{2,}", text.lower()))


def plain_letter(letter):
    """é is e. Only letters, because ½ and ² must not become other numbers."""
    return unicodedata.normalize("NFKD", letter) if letter.isalpha() else letter


def plain_line(line):
    """A line in an old Marathi font is no English. But its real English words must be read."""
    if is_broken_font(line):
        return " ".join(re.findall(r"(?<!\S)[A-Za-z]{4,}(?!\S)|\d+", line)) or line
    return ACCENTS.sub("", "".join(map(plain_letter, line))).translate(LOOK_ALIKE)


def join(match):
    """The official texts have typing errors such as "affectsthe". So over a space no part may be
    a word of its own, and over a hyphen not both."""
    first, second = match[1].lower(), match[2].lower()
    words = {first, second} & known()
    if first + second in known() and len(words) < (2 if "-" in match[0] else 1):
        return match[1]
    return match[0]


def plain_words(text):
    lines = [plain_line(line) for line in NO_WIDTH.sub("", text).splitlines()]
    text = SPACED.sub(lambda match: match[0].replace(" ", ""), "\n".join(lines))
    return TWO_PARTS.sub(join, text)
