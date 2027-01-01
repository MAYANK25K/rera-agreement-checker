"""POST /ask: takes one question about the rules and returns the checked answer for the page.

app/main.py adds it to the web API. The answer is made by app/ask.py, just as it was measured; this
file only checks the question and names what is down. app/answer_page.py prepares the reply.
A question can hold private facts, so its text never goes into the log, also not with an error.
"""

import json
import logging
from concurrent.futures import ThreadPoolExecutor

import psycopg
from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app import llm
from app.answer_page import for_page
from app.ask import ask
from app.db import connect
from app.trace import numbered, trace
from app.upload import asked, count_request

# web/src/words.js has the same limit. The longest question of the evals has about 300 letters.
MOST_LETTERS = 500
# The longest of the 110 measured answers took 250 seconds (phase-7-answers-search.json).
ANSWER_SECONDS = 300
# One letter can need 12 bytes in JSON, and the field name needs a few more.
MOST_BYTES = 12 * MOST_LETTERS + 100
TOO_LONG = f"This question is too long. The limit is {MOST_LETTERS} letters."
NO_MODEL = (
    "We cannot answer now, because the language model is not running. Please try again later."
)
NO_RULES = "We cannot open our collection of the rules now. Please try again later."
NO_REPLY = "A program that we need for the answer did not reply. Please try again later."
TOO_SLOW = "This answer took too long, so we stopped. Please try again later."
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


def failed(status, message, error, note):
    """The kind of error goes into the log. Its own words do not, because they can hold the text."""
    note["problem"] = type(error).__name__
    return HTTPException(status, message)


def find_answer(words, conn, note):
    """The reply for the page. The log gets only counts."""
    result = ask(words, conn)
    counts = {"searches": 1 + len(result["searches"]), "clauses": len(result["clauses"])}
    trace(log, note["id"], {"step": "search"} | counts, result["steps"])
    page = for_page(result)
    note |= {"result": page["status"].replace(" ", "-"), "quotes": len(page["quotes"])}
    return page


def run_question(words, note):
    # Another model at this address was never measured for this work, so it counts as off.
    if not llm.answer_model_is_on():
        raise HTTPException(503, NO_MODEL)
    try:
        with connect() as conn:
            # An empty or half filled database would end in an untrue "I did not find this".
            filled = "SELECT bool_and(embedding IS NOT NULL) FROM pieces"
            if not conn.execute(filled).fetchone()[0]:
                raise psycopg.DataError("the rules are not stored yet")
            return find_answer(words, conn, note)
    except psycopg.Error as error:
        raise failed(503, NO_RULES, error, note) from None
    except RuntimeError as error:  # app/llm.py: a server did not reply after three tries
        raise failed(503, NO_REPLY, error, note) from None
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        raise failed(500, FAILED, error, note) from None


def run_in_time(words, note):
    """Give up after ANSWER_SECONDS. The call that runs then ends by itself, nobody waits for it."""
    pool = ThreadPoolExecutor(1)
    job = pool.submit(run_question, words, note)
    pool.shutdown(wait=False)
    try:
        return job.result(ANSWER_SECONDS)
    except TimeoutError:
        raise HTTPException(504, TOO_SLOW) from None


async def answer(request, note):
    words = await read_question(request)
    count_request(asked, "questions")
    return await run_in_threadpool(run_in_time, words, note)


@router.post("/ask")
async def answer_question(request: Request):
    """The body is JSON: {"question": "..."}."""
    return await numbered(log, "ask", request, answer, result="none", quotes=0)
