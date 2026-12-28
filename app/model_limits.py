"""Chooses what the model may read of an agreement, and which doubts stay with code.

app/read_clause.py calls it. Code gives the model the sentences that it judged, more sentences on
the same subject, and the words of the official form to compare with. Doubts about a number, and
points where the law and the official form disagree, never go to the model.
"""

from app.compare_clause import MANY, NEVER, NOT_READ, OTHER_AMOUNT, has, judge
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
    return doubt in (NOT_READ, MANY, OTHER_AMOUNT) or has(
        OPEN_POINT.get(clause, NEVER), " ".join(texts)
    )


def official_words(part):
    """The shortest sentence of the official texts that code itself calls "matches". Without it the
    model compared with the Act alone, and called the words of the official form a change."""
    if not part.keys() & {"limit", "needs", "must"}:
        return ""  # code has nothing to compare there, so its "matches" says too little
    about = [s for s in official_sentences() if is_about(s, part)]
    good = [s["text"] for s in about if (judge(s, part) or [""])[0] == "matches"]
    return min(good, key=len, default="")


def passages(all_sentences, part, clause):
    """The sentences that code judged, and more on the subject while there is room. Two empty lists
    when the judged ones do not all fit, because the server has no room for more."""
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
