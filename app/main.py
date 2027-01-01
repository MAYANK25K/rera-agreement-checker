"""The web API: takes one PDF and returns the result for the eight protected clauses.

Start it with: uv run uvicorn app.main:app --host 127.0.0.1 --port 8000. The built page from
web/ is served at the same address, and app/question.py answers the questions (POST /ask). An
upload stays in memory only and is gone after the check. The text of an agreement is private, so
the log has only ids, sizes, seconds and labels. The limits are in app/upload.py and app/settings.py.
"""

import logging
import subprocess
import time
from collections import Counter
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from app import llm
from app.check import check_pages
from app.check_file import check_file
from app.checked import prompt
from app.feedback import open_votes, read_vote, store
from app.hide import hide_record
from app.mark_file import mark_file
from app.question import router
from app.sources import sources
from app.trace import numbered, trace
from app.upload import SETTINGS, count_request, read_upload, refuse

PAGE = Path(__file__).parent.parent / "web" / "dist"

log = logging.getLogger("uvicorn.error")
# A second safety net: our own lines hold no text, but a later change could forget that.
log.addFilter(hide_record)
# Reading a PDF is the heavy part for the processor, so only one is read at a time.
one_at_a_time = Lock()
app = FastAPI(title="RERA Agreement Checker")
app.include_router(router)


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
    start, steps = time.monotonic(), []
    found = read_file(data) | {"steps": steps}
    found["seconds"] = round(time.monotonic() - start, 2)
    texts, seen = found.pop("texts", {}), found.pop("seen", None)
    unread = found.setdefault("unread", [])
    try:
        unsure = any(row["label"] == "not sure" for row in found.get("clauses", []))
        if unsure and llm.answer_model_is_on():
            found["clauses"] = check_pages(
                texts, use_model=True, steps=steps, seen=seen, unread_words=unread
            )
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        # The result of code is complete, so the user gets it. The log names the kind of error.
        found["model_error"] = type(error).__name__
    return found | {"checked_by": checked_by(steps)}


def places(data, rows):
    """Where each clause stands on its page. Without it the user still gets the whole result."""
    with one_at_a_time:
        try:
            return mark_file(data, rows, SETTINGS["MAX_SECONDS"])
        except Exception:  # noqa: BLE001 - any kind of error can hold the text
            log.warning("no marks for this agreement")
            return {"sizes": [], "marks": {}}


async def answer(request, note):
    """Return the clauses with their sources, and write the facts for the log into `note`."""
    data = await read_upload(request)
    count_request()  # a refused file costs nothing, so it must not block the next user
    note["bytes"] = len(data)
    found = await run_in_threadpool(run_check, data)
    note["pages"] = found["pages"]
    read = {"step": "read", "pages": found["pages"], "seconds": found["seconds"]}
    trace(log, note["id"], read, found["steps"])
    if "model_error" in found:
        note["problem"] = found["model_error"]
    if "error" in found:
        note["problem"] = found["error"].replace(" ", "-")
        refuse(found["error"])
    for row in found["clauses"]:
        source = sources()[row["doc"]]
        row |= {"doc_title": source["title"], "doc_link": source["link"]}
    labels = Counter(row["label"].replace(" ", "-") for row in found["clauses"])
    note["labels"] = ",".join(f"{label}:{n}" for label, n in labels.most_common())
    open_votes(note["id"])
    shown = {name: found[name] for name in ("clauses", "checked_by", "unread")}
    return shown | await run_in_threadpool(places, data, found["clauses"])


@app.post("/check")
async def check(request: Request):
    """The body is the PDF itself. A form upload would first be written to a file on the disk."""
    return await numbered(log, "check", request, answer, bytes=0, pages=0, labels="none")


@app.post("/feedback")
async def feedback(request: Request):
    await run_in_threadpool(store, await read_vote(request))
    return {"status": "stored"}


@app.get("/health")
def health():
    return {"status": "ok"}


# This comes last, because it answers every other address. The tests run without a built page.
if PAGE.is_dir():
    app.mount("/", StaticFiles(directory=PAGE, html=True))
