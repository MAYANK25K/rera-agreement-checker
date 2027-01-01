"""Picks saved question runs for the demo page and splits each answer into its words and its quotes.

evals/demo_page.py calls it. The pick follows RULE and only the order of the file, so nobody can
choose the good answers by hand. Set ANSWERS to the answer file of the version that the app uses.
"""

import re

from app.answer_form import LAWYER
from data.get_docs import DATA
from evals.check_labels import read_rows
from evals.phase_7_tables import load

EVALS = DATA.parent / "evals"
ANSWERS = "phase-7-answers-search-no-repeat.json"
RULE = (
    "The first question of each group in our test file, and the first one of each result that "
    "these do not show. Nobody chose them by hand."
)
# (refused, passed): the colour of the page and the word in it.
OUTCOMES = {
    (False, True): ("matches", "Right"),
    (False, False): ("differs", "Wrong"),
    (True, True): ("not sure", "Refused, rightly"),
    (True, False): ("missing", "Refused, wrongly"),
}
# The line that code writes above each quote: [2] act-2016, page 14: "
SOURCE = re.compile(r'^\[(\d+)\] ([\w-]+), page (\d+(?: to \d+)?): "', re.MULTILINE)


def outcome(row):
    return OUTCOMES[row["refused"], row["verdict"]["pass"]]


def pick_questions(rows):
    """See RULE. The rows stay in the order of the file."""
    by_group, by_outcome = {}, {}
    for row in rows:
        by_group.setdefault(row["group"], row["id"])
    picked = set(by_group.values())
    shown = {outcome(row) for row in rows if row["id"] in picked}
    for row in rows:
        by_outcome.setdefault(outcome(row), row["id"])
    picked |= {first for kind, first in by_outcome.items() if kind not in shown}
    return [row for row in rows if row["id"] in picked]


def first_source(answer):
    return SOURCE.search(answer)


def source_link(doc):
    """The title and the official link of a document, as the web API sends them."""
    row = next(row for row in read_rows(DATA / "sources.csv") if row["id"] == doc)
    return {"doc_title": row["title"], "doc_link": row["link"]}


def split_answer(answer):
    """The written words, and each quote with its document, page and link."""
    text = answer.replace(LAWYER, "").strip()
    found = list(SOURCE.finditer(text))
    if not found:
        return text, []
    ends = [match.start() for match in found[1:]] + [len(text)]
    quotes = [
        {"number": match[1], "page": match[3], "quote": text[match.end() : end].strip()[:-1]}
        | source_link(match[2])
        for match, end in zip(found, ends, strict=True)
    ]
    return text[: found[0].start()].strip(), quotes


def shown_question(row, label):
    words, quotes = split_answer(row["answer"])
    colour, word = outcome(row)
    return {
        "id": row["id"],
        "group": row["group"],
        "question": row["question"],
        "answer": words,
        "quotes": quotes,
        "label": colour,
        "word": word,
        "reason": row["verdict"]["reason"],
        "facts": label["facts"],
    }


def questions():
    """The picked questions and what the page says about the run they come from."""
    saved = load(ANSWERS)
    labels = {row["id"]: row for row in read_rows(EVALS / "questions.csv")}
    return {
        "questions": [shown_question(r, labels[r["id"]]) for r in pick_questions(saved["rows"])],
        "answer_run": {
            "date": saved["date"][:10],
            "commit": saved["commit"],
            "model": saved["model"],
            "judge": saved["judge"]["model"],
            "rule": RULE,
        },
    }
