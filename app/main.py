"""The web API: takes one PDF and returns the result for the eight protected clauses.

Start it with: uv run uvicorn app.main:app --host 127.0.0.1 --port 8000. The built page from
web/ is served at the same address. An upload stays in memory only and is gone after the check.
The text of an agreement is private, so it never goes into the log, also not with an error.
"""

import csv
import logging
from functools import cache
from pathlib import Path
from threading import Lock

import pypdfium2
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from app import llm
from app.check import NoText, check_pages
from app.checked import prompt
from data.get_docs import DATA, pdf_pages

# web/src/words.js has the same limit, so the page can say it before it sends the file.
MOST_BYTES = 20 * 1024 * 1024
PAGE = Path(__file__).parent.parent / "web" / "dist"

log = logging.getLogger("uvicorn.error")
# The PDF library may not run in two threads at the same time, so only the reading waits.
one_at_a_time = Lock()
app = FastAPI(title="RERA Agreement Checker")


@cache
def sources():
    """The title and the official link of each document, by its id."""
    with (DATA / "sources.csv").open(encoding="utf-8", newline="") as file:
        return {row["id"]: row for row in csv.DictReader(file)}


async def read_upload(request):
    """Read the file part by part and stop at the limit, so a huge file never fills the memory."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > MOST_BYTES:
            most = MOST_BYTES // 1024**2
            raise HTTPException(413, f"This file is too large. The limit is {most} MB.")
    if not data:
        raise HTTPException(400, "The file is empty. Please choose your agreement as a PDF.")
    # Some programs write a few bytes before this mark, and PDF readers allow that.
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(415, "This file is not a PDF. Please choose a PDF file.")
    return bytes(data)


def checked_by(steps):
    """Who made the result, so that a complaint can be repeated. A model counts when it replied."""
    if not any("prompt_tokens" in step for step in steps):
        return "code only"
    return f"code and {llm.ANSWER_MODEL}, prompt {prompt('clause')[0]}"


def run_check(data):
    """Check the agreement. An error is logged by its kind only, because it can hold the text."""
    try:
        with one_at_a_time:
            pages = pdf_pages(data)
        # Without our answer model the check is made by code alone.
        steps = []
        rows = check_pages(pages, use_model=True, steps=steps)
    except pypdfium2.PdfiumError:
        message = "We could not open this PDF. It may be damaged or need a password."
        raise HTTPException(422, message) from None
    except NoText:
        message = "This PDF has no text, so it may be a scan. We can only read a PDF with text."
        raise HTTPException(422, message) from None
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        log.error("The check failed: %s", type(error).__name__)
        message = "Something went wrong on our side. Your file was not kept. Please try again."
        raise HTTPException(500, message) from None
    for row in rows:
        source = sources()[row["doc"]]
        row |= {"doc_title": source["title"], "doc_link": source["link"]}
    return {"clauses": rows, "checked_by": checked_by(steps)}


@app.post("/check")
async def check(request: Request):
    """The body is the PDF itself. A form upload would first be written to a file on the disk."""
    data = await read_upload(request)
    return await run_in_threadpool(run_check, data)


@app.get("/health")
def health():
    return {"status": "ok"}


# This comes last, because it answers every other address. The tests run without a built page.
if PAGE.is_dir():
    app.mount("/", StaticFiles(directory=PAGE, html=True))
