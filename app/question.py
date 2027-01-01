"""POST /ask: takes one question about the rules and returns the checked answer for the page.

app/main.py adds it to the web API. The answer is made by app/ask.py, just as it was measured; this
file only checks the question, names what is down, and puts a title and a link to each quote.
A question can hold private facts, so its text never goes into the log, also not with an error.
"""

import json
import logging

import psycopg
from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app import llm
from app.answer import VERSION
from app.answer_form import LAWYER, right_numbers
from app.ask import ask
from app.cited import NUMBER
from app.db import connect
from app.sources import sources
from app.upload import asked, count_request

# web/src/words.js has the same limit. The longest question of the evals has about 300 letters.
MOST_LETTERS = 500
# One letter can need 12 bytes in JSON, and the field name needs a few more.
MOST_BYTES = 12 * MOST_LETTERS + 100
TOO_LONG = f"This question is too long. The limit is {MOST_LETTERS} letters."
NO_MODEL = (
    "We cannot answer now, because the language model is not running. Please try again later."
)
NO_RULES = "We cannot open our collection of the rules now. Please try again later."
NO_REPLY = "A program that we need for the answer did not reply. Please try again later."
FAILED = "Something went wrong on our side. Please try again."

log = logging.getLogger("uvicorn.error")
router = APIRouter()


async def read_question(request):
    """The question from the JSON body. Reading stops at the limit, so the memory never fills."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > MOST_BYTES:
            raise HTTPException(413, TOO_LONG)
    try:
        words = json.loads(data)["question"].strip()
    except (ValueError, LookupError, TypeError, AttributeError, RecursionError):
        words = ""
    if not words:
        raise HTTPException(400, "Please write your question first.")
    if len(words) > MOST_LETTERS:
        raise HTTPException(413, TOO_LONG)
    return words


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


def problem(status, message, error):
    """The kind of error goes into the log. Its own words do not, because they can hold the text."""
    log.error("The question failed: %s", type(error).__name__)
    return HTTPException(status, message)


def run_question(words):
    # Another model at this address was never measured for this work, so it counts as off.
    if not llm.answer_model_is_on():
        raise HTTPException(503, NO_MODEL)
    try:
        with connect() as conn:
            # Without this look, an empty database would end in an untrue "I did not find this".
            filled = "SELECT EXISTS (SELECT 1 FROM pieces WHERE embedding IS NOT NULL)"
            if not conn.execute(filled).fetchone()[0]:
                raise psycopg.DataError("no rules are stored")
            return for_page(ask(words, conn))
    except psycopg.Error as error:
        raise problem(503, NO_RULES, error) from None
    except RuntimeError as error:  # app/llm.py: a server did not reply after three tries
        raise problem(503, NO_REPLY, error) from None
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        raise problem(500, FAILED, error) from None


@router.post("/ask")
async def answer_question(request: Request):
    """The body is JSON: {"question": "..."}."""
    words = await read_question(request)
    count_request(asked, "questions")
    return await run_in_threadpool(run_question, words)
