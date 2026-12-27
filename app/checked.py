"""Writes an answer that code can check: a fixed form with quotes, their clause numbers and the answer.

evals/run_f.py calls it. Every quote must stand word for word in its clause (app/answer_form.py).
If one does not, the model gets one more try, and then we say "not sure". If the clauses do not fit
the question, the model writes better search words and we search again, at most two times.
"""

import json
from itertools import zip_longest
from pathlib import Path

from app.answer import NOT_FOUND, numbered
from app.answer_form import answer_text, form_schema, problems, schema
from app.llm import chat
from app.replaced import with_notes

PROMPTS = Path(__file__).parent / "prompts"
NOT_SURE = "I am not sure. I found no exact words in the documents that prove an answer."
MOST_SEARCHES = 2
# Four long quotes and an answer. Free answers used up to 700, and the form repeats names and marks.
MOST_TOKENS = 1000


def prompt(name):
    """The version in the first line of a prompt file, and the text under it."""
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8").split("\n", 1)


def ask(talk, form, steps):
    """One reply of the model as a dict, or None when it was cut off. Also returns the talk with the
    reply in it: a follow-up then starts with the same text, and the server can reuse its work."""
    text, usage = chat(talk, max_tokens=MOST_TOKENS, response_format=form)
    try:
        reply = json.loads(text)
    except ValueError:
        reply = None
    steps.append({"reply": reply} | {k: usage[k] for k in ("prompt_tokens", "completion_tokens")})
    return talk + [{"role": "assistant", "content": text}], reply


def ask_form(question, clauses, rows, steps):
    system = f"{prompt('checked')[1]}\nClauses:\n\n{numbered(with_notes(clauses, rows))}"
    talk = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    return ask(talk, form_schema(len(clauses)), steps)


def follow_up(talk, name, **parts):
    return talk + [{"role": "user", "content": prompt(name)[1].format(**parts)}]


def mix(lists, keep):
    """The best clause of each search, then the second of each, and so on, each clause once. The old
    clauses often hold half of the answer, so the new ones do not push them all out."""
    unique = {}
    for piece in (p for places in zip_longest(*lists) for p in places if p):
        unique.setdefault(piece["id"], piece)
    return list(unique.values())[:keep]


def better_words(talk, tried, steps):
    """A new search line for the part that is missing, or "" when the model gives none."""
    tried = "\n".join(f"- {words}" for words in tried)
    form = schema("search", {"search": {"type": "string", "maxLength": 200}})
    reply = ask(follow_up(talk, "search_again", searches=tried), form, steps)[1]
    return reply["search"].strip() if reply else ""


def search_until_it_fits(question, clauses, search, rows, steps):
    """Ask, and while the clauses do not fit, search with better words and ask again.
    `search` takes the words and gives clauses, best first. None means no second search."""
    lists, searches = [clauses], []
    talk, reply = ask_form(question, clauses, rows, steps)
    while search and reply and len(searches) < MOST_SEARCHES:
        if reply["clauses_fit"] and not reply["not_found"]:
            break
        words = better_words(talk, [question, *searches], steps)
        if not words:
            break
        searches.append(words)
        lists.append(search(words))
        clauses = mix(lists, len(clauses))
        talk, reply = ask_form(question, clauses, rows, steps)
    return talk, reply, clauses, searches


def checked_answer(question, clauses, search=None, rows=()):
    """The answer with its status, the clauses of the last round, the searches and every step.
    `rows` are old rules to mark. None are marked by default: in phase 6 the marks did not win."""
    steps = []
    talk, reply, clauses, searches = search_until_it_fits(question, clauses, search, rows, steps)
    wrong = problems(reply, clauses, rows)
    if wrong:
        talk = follow_up(talk, "quote_again", problems="\n".join(wrong))
        reply = ask(talk, form_schema(len(clauses)), steps)[1]
        wrong = problems(reply, clauses, rows)
    if wrong:
        status, text = "not sure", NOT_SURE
    elif reply["not_found"]:
        status, text = "not found", f"{NOT_FOUND}."
    else:
        status, text = "answered", answer_text(reply, clauses, rows)
    more = {"clauses": clauses, "searches": searches, "steps": steps, "problems": wrong}
    return {"status": status, "answer": text} | more
