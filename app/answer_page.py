"""Turns the result of app/ask.py into the parts that the page shows.

app/question.py calls for_page(). Each quote gets the title, the pages and the link of its document,
so the user can open the official text. A text that the answer names without a quote comes apart.
"""

from app import llm
from app.answer import VERSION
from app.answer_form import LAWYER, right_numbers
from app.cited import NUMBER
from app.sources import sources


def last_form(steps):
    """The form that the answer was printed from. A step of the second search has no quotes."""
    replies = [step["reply"] for step in steps]
    return next(reply for reply in reversed(replies) if reply and "quotes" in reply)


def only_answer(form):
    """The written answer without the lawyer line, because the page shows that line itself."""
    return form["answer"].replace(LAWYER, "").strip()


def source_row(number, clause, quote=""):
    """Where a text stands, with the number that the answer uses for it, like [2]."""
    first, last = clause["page"], clause.get("last_page", clause["page"])
    source = sources()[clause["doc"]]
    return {
        "number": number,
        "quote": quote,
        "pages": str(first) if first == last else f"{first} to {last}",
        "doc_title": source["title"],
        "doc_link": source["link"],
    }


def for_page(result):
    """The result of ask() in parts. Texts that the answer names but does not quote come apart."""
    page = {"status": result["status"], "answer": result["answer"], "quotes": [], "also_named": []}
    page["answered_by"] = f"{llm.ANSWER_MODEL}, prompt {VERSION}"
    if result["status"] != "answered":
        return page
    clauses = result["clauses"]
    form = right_numbers(last_form(result["steps"]), clauses)
    quotes = [(q["clause"], q["quote"]) for q in form["quotes"]]
    named = {int(number) for number in NUMBER.findall(form["answer"])} - {n for n, _ in quotes}
    return page | {
        "answer": only_answer(form),
        "quotes": [source_row(n, clauses[n - 1], words) for n, words in quotes],
        "also_named": [
            source_row(n, clauses[n - 1]) for n in sorted(named) if 1 <= n <= len(clauses)
        ],
    }
