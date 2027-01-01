"""Writes an answer, asks the model to prove it with quotes and clause numbers, and checks each quote.

app/ask.py and evals/run_f.py call it. The answer is written freely first (app/answer.py), because an
answer written inside the form left out facts. A quote not word for word in its clause gets one more
try, then "not sure". If the clauses do not fit, we search again with better words, at most two times.
"""

import json
from itertools import zip_longest
from pathlib import Path

from app.answer import NOT_FOUND, messages, refused
from app.answer_form import answer_text, form_schema, problems, right_numbers, schema
from app.cache import plain
from app.llm import chat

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


def ask_form(question, clauses, steps):
    """The free answer first, then its proof as a second step of the same talk."""
    talk = messages(question, clauses)
    text, usage = chat(talk)
    if refused(text):
        reply = {"answer": "", "quotes": [], "clauses_fit": False, "not_found": True}
        steps.append(
            {"reply": reply} | {k: usage[k] for k in ("prompt_tokens", "completion_tokens")}
        )
        return talk + [{"role": "assistant", "content": text}], reply
    talk = follow_up(talk + [{"role": "assistant", "content": text}], "proof")
    talk, proof = ask(talk, form_schema(len(clauses)), steps)
    reply = proof and proof | {"answer": text, "not_found": False}
    steps[-1]["reply"] = reply
    steps[-1]["completion_tokens"] += usage["completion_tokens"]
    return talk, reply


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


def same_line(words, tried):
    """True when a search line was used before. Capitals and spaces do not count."""
    return plain(words) in map(plain, tried)


def nothing_new(words, tried):
    """True when a search line can find nothing new: no letter or number in it, or used before."""
    return not any(mark.isalnum() for mark in words) or same_line(words, tried)


def search_until_it_fits(question, clauses, search, steps):
    """Ask, and while the clauses do not fit, search with better words and ask again.
    `search` takes the words and gives clauses, best first. None means no second search."""
    lists, searches = [clauses], []
    talk, reply = ask_form(question, clauses, steps)
    while search and reply and len(searches) < MOST_SEARCHES:
        if reply["clauses_fit"] and not reply["not_found"]:
            break
        words = better_words(talk, [question, *searches], steps)
        # The same line finds the same clauses, so another round could only repeat the last answer.
        if nothing_new(words, [question, *searches]):
            break
        searches.append(words)
        lists.append(search(words))
        clauses = mix(lists, len(clauses))
        talk, reply = ask_form(question, clauses, steps)
    return talk, reply, clauses, searches


def checked_answer(question, clauses, search=None):
    """The answer with its status, the clauses of the last round, the searches and every step."""
    steps = []
    talk, reply, clauses, searches = search_until_it_fits(question, clauses, search, steps)
    reply = right_numbers(reply, clauses)
    wrong = problems(reply, clauses)
    if wrong:
        talk = follow_up(talk, "quote_again", problems="\n".join(wrong))
        reply = ask(talk, form_schema(len(clauses), whole=True), steps)[1]
        reply = right_numbers(reply, clauses)
        wrong = problems(reply, clauses)
    if wrong:
        status, text = "not sure", NOT_SURE
    elif reply["not_found"]:
        status, text = "not found", f"{NOT_FOUND}."
    else:
        status, text = "answered", answer_text(reply, clauses)
    more = {"clauses": clauses, "searches": searches, "steps": steps, "problems": wrong}
    return {"status": status, "answer": text} | more
