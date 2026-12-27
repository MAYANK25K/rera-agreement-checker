"""Counts on saved answers, by code: is every quote real, and does every statement have a quote?

evals/quote_failures.py and evals/trust_scores.py call it. It reads free text, because the answers
before phase 7 are free text; the answers of phase 7 are printed in the same way and read the same
way, so old and new are counted alike. It cannot tell whether a real quote supports the statement.
"""

import re
from collections import Counter

from app.quotes import SHORTEST_QUOTE, source_of

IN_CLAUSE, OTHER, NOWHERE = "in its clause", "in another clause", "in no clause"
NO_NUMBER = "real, but no clause number"
# A paragraph, or one quote mark inside it.
MARK = re.compile(r'\n\n|"')
NUMBER = re.compile(r"\[(\d+)\]")
# A new sentence starts with a capital letter. So "No. 54" and "per cent. of" are not cut.
SENTENCE = re.compile(r"(?<=[^\W_][.!?]|[\])*][.!?])\s+(?=[*\[]*[A-Z])|(?<=।)\s+")
LAWYER = re.compile(r"not legal advice|lawyer must confirm|कानूनी सलाह|वकील की पुष्टि", re.IGNORECASE)
# "The rule states" and shorter only leads to a quote.
SHORTEST_STATEMENT = 4


def straight(text):
    return re.sub("[“”„]", '"', text)


def quote_spans(text):
    """(start, end) of each outer quote, without its marks. A mark after a space opens, any other
    closes. An answer that copies a whole NOTE line counts by the quotes inside it, because the
    NOTE is our own text and not a quote. A blank line ends a quote that was never closed."""
    spans, open_at = [], []
    for mark in MARK.finditer(text):
        at = mark.start()
        if mark[0] != '"':
            open_at = []
        elif at == 0 or text[at - 1] in " \n\t(*[":
            open_at.append(at + 1)
        elif open_at:
            start = open_at.pop()
            outer = all(text.startswith("NOTE", place) for place in open_at)
            if outer and not text.startswith("NOTE", start):
                spans.append((start, at))
    return spans


def named_clause(text, start, end):
    """The number right after the quote, else the last one before it, else the next one after it.
    Only inside the paragraph: a number further away belongs to something else."""
    after = re.match(r"[ \t.,;:)*]*\[(\d+)\]", text[end:])
    if after:
        return int(after[1])
    before = NUMBER.findall(text[:start].rpartition("\n\n")[2])
    later = NUMBER.findall(text[end:].partition("\n\n")[0])
    return int(before[-1]) if before else int(later[0]) if later else None


def cited_quotes(answer):
    """(clause number or None, quote) for each quote that is long enough to prove something."""
    text = straight(answer)
    return [
        (named_clause(text, start - 1, end + 1), text[start:end])
        for start, end in quote_spans(text)
        if len(re.sub(r"\s", "", text[start:end])) >= SHORTEST_QUOTE
    ]


def place_of(number, quote, texts, rows):
    if number and number <= len(texts) and source_of(quote, texts[number - 1], rows):
        return IN_CLAUSE
    if any(source_of(quote, text, rows) for text in texts):
        return OTHER if number else NO_NUMBER
    return NOWHERE


def statements(line):
    """The sentences of a line that say something: no introduction, no lawyer line, no short label."""
    for sentence in SENTENCE.split(line):
        words = re.sub(r"<real>|\[\d+\]", "", sentence).strip(" -.")
        long_enough = len(words.split()) >= SHORTEST_STATEMENT
        if long_enough and not words.endswith(":") and not LAWYER.search(words):
            yield words, {int(n) for n in NUMBER.findall(sentence)}


def bare_statements(answer, texts, rows):
    """Sentences of the model with no real quote on their line and no number of a clause that a
    quote proves. The first sentence is the short answer to all that follows, so one real quote
    anywhere is enough for it."""
    places = {(n, q): place_of(n, q, texts, rows) for n, q in cited_quotes(answer)}
    real = {q for (_, q), place in places.items() if place != NOWHERE}
    proven = {n for (n, _), place in places.items() if place == IN_CLAUSE}
    # A quote can run over several lines, so it is swapped for a mark before the lines are cut.
    text = straight(answer)
    for start, end in reversed(quote_spans(text)):
        mark = " <real> " if text[start:end] in real else " "
        text = text[: start - 1] + mark + text[end + 1 :]
    bare, first = [], True
    for line in text.replace("*", "").splitlines():
        for words, numbers in statements(line):
            if not ("<real>" in line or numbers & proven or (first and real)):
                bare.append(words)
            first = False
    return bare


def answer_facts(row, texts, rows):
    """What code can say about one saved answer. A refusal has nothing to prove."""
    quotes = [] if row["refused"] else cited_quotes(row["answer"])
    return {
        "id": row["id"],
        "group": row["group"],
        "refused": row["refused"],
        "right": row.get("verdict", {}).get("pass"),
        "reached": row.get("quote_reached"),
        "quotes": [
            {"clause": n, "quote": q, "place": place_of(n, q, texts, rows)} for n, q in quotes
        ],
        "bare": [] if row["refused"] else bare_statements(row["answer"], texts, rows),
    }


def count_answers(facts):
    """Totals over answers that are not refusals. An answer can stand in more than one line."""
    given = [f for f in facts if not f["refused"]]
    places = [{q["place"] for q in f["quotes"]} for f in given]
    return {
        "answers": len(given),
        "quotes": dict(Counter(q["place"] for f in given for q in f["quotes"])),
        "answers_with_a_quote_in_no_clause": sum(NOWHERE in p for p in places),
        "answers_with_a_quote_in_another_clause": sum(OTHER in p for p in places),
        "answers_without_a_real_quote": sum(not p - {NOWHERE} for p in places),
        "answers_with_a_statement_without_a_quote": sum(bool(f["bare"]) for f in given),
        "statements_without_a_quote": sum(len(f["bare"]) for f in given),
        "answers_where_code_finds_nothing_wrong": sum(
            p == {IN_CLAUSE} and not f["bare"] for p, f in zip(places, given, strict=True)
        ),
    }
