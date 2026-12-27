"""The web API: takes one PDF and returns the result for the eight protected clauses.

Start it with: uv run uvicorn app.main:app --host 127.0.0.1 --port 8000. The built page from
web/ is served at the same address. An upload stays in memory only and is gone after the check.
The text of an agreement is private, so the log line of a request has only its id, size, pages,
seconds and labels. The limits are in app/settings.py.
"""

import csv
import logging
import subprocess
import time
from collections import Counter, deque
from functools import cache
from pathlib import Path
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import llm
from app.check import check_pages
from app.check_file import check_file
from app.checked import prompt
from app.hide import hide_record
from app.settings import read_settings
from data.get_docs import DATA

PAGE = Path(__file__).parent.parent / "web" / "dist"
SETTINGS = read_settings()

log = logging.getLogger("uvicorn.error")
# A second safety net: our own lines hold no text, but a later change could forget that.
log.addFilter(hide_record)
# Reading a PDF is the heavy part for the processor, so only one is read at a time.
one_at_a_time = Lock()
recent = deque()  # the start times of the checks in the last minute
app = FastAPI(title="RERA Agreement Checker")


@cache
def sources():
    """The title and the official link of each document, by its id."""
    with (DATA / "sources.csv").open(encoding="utf-8", newline="") as file:
        return {row["id"]: row for row in csv.DictReader(file)}


def count_request():
    """One count for everybody, because the limit protects the computer and not one user."""
    now = time.monotonic()
    while recent and now - recent[0] > 60:
        recent.popleft()
    if len(recent) >= SETTINGS["CHECKS_PER_MINUTE"]:
        raise HTTPException(429, "Too many checks in the last minute. Please try again soon.")
    recent.append(now)


async def read_upload(request):
    """Read the file part by part and stop at the limit, so a huge file never fills the memory."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > SETTINGS["MAX_MB"] * 1024**2:
            most = SETTINGS["MAX_MB"]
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


def read_file(data):
    """Read and check one PDF by code, in its own process. Every problem gets a clear message."""
    if not one_at_a_time.acquire(timeout=SETTINGS["MAX_SECONDS"]):
        raise HTTPException(503, "Another agreement is being read. Please try again soon.")
    try:
        return check_file(data, SETTINGS["MAX_PAGES"], SETTINGS["MAX_SECONDS"])
    except subprocess.TimeoutExpired:
        raise HTTPException(504, "This agreement took too long, so we stopped.") from None
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        return {"pages": 0, "error": type(error).__name__}
    finally:
        one_at_a_time.release()


def run_check(data):
    """Code first. The model reads after that, so a second user does not wait for it."""
    found, steps = read_file(data), []
    texts, seen = found.pop("texts", {}), found.pop("seen", None)
    try:
        if any(row["label"] == "not sure" for row in found.get("clauses", [])):
            # Without our answer model this gives the same rows again.
            found["clauses"] = check_pages(texts, use_model=True, steps=steps, seen=seen)
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        return {"pages": found["pages"], "error": type(error).__name__}
    return found | {"checked_by": checked_by(steps)}


def refuse(kind):
    """The kind of an error goes into the log, and the user gets a message in plain words."""
    if kind == "too many pages":
        most = SETTINGS["MAX_PAGES"]
        raise HTTPException(413, f"This file is too long. The limit is {most} pages.")
    if kind == "cannot open":
        message = "We could not open this PDF. It may be damaged or need a password."
        raise HTTPException(422, message)
    if kind == "no text":
        message = (
            "We found no text in this PDF. It may be a scan or a photo, which we cannot read yet."
        )
        raise HTTPException(422, message)
    log.error("The check failed: %s", kind)
    message = "Something went wrong on our side. Your file was not kept. Please try again."
    raise HTTPException(500, message)


async def answer(request, note):
    """Return the clauses with their sources, and write the facts for the log into `note`."""
    count_request()
    data = await read_upload(request)
    note["bytes"] = len(data)
    found = await run_in_threadpool(run_check, data)
    note["pages"] = found["pages"]
    if "error" in found:
        refuse(found["error"])
    for row in found["clauses"]:
        source = sources()[row["doc"]]
        row |= {"doc_title": source["title"], "doc_link": source["link"]}
    labels = Counter(row["label"].replace(" ", "-") for row in found["clauses"])
    note["labels"] = ",".join(f"{label}:{n}" for label, n in labels.most_common())
    return {"clauses": found["clauses"], "checked_by": found["checked_by"]}


@app.post("/check")
async def check(request: Request):
    """The body is the PDF itself. A form upload would first be written to a file on the disk."""
    start = time.monotonic()
    note = {"id": uuid4().hex[:8], "status": 200, "bytes": 0, "pages": 0, "labels": "none"}
    try:
        body = await answer(request, note)
    except HTTPException as error:
        note["status"], body = error.status_code, {"detail": error.detail}
    note["seconds"] = round(time.monotonic() - start, 2)
    log.info("check %s", " ".join(f"{name}={value}" for name, value in note.items()))
    headers = {"X-Request-Id": note["id"]}
    return JSONResponse({"id": note["id"]} | body, note["status"], headers)


@app.get("/health")
def health():
    return {"status": "ok"}


# This comes last, because it answers every other address. The tests run without a built page.
if PAGE.is_dir():
    app.mount("/", StaticFiles(directory=PAGE, html=True))
