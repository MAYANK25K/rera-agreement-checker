"""Gives each request one id, and writes it into the reply, the log line and the line of each step.

app/main.py uses it for a check and app/question.py for a question. Such a list of steps is called a
trace. It shows where the time went and what the model did. It never holds text: the replies of the
model quote the agreement or the question, so only their size, time and use go into the log.
"""

import time
from uuid import uuid4

from fastapi import HTTPException
from fastapi.responses import JSONResponse

FACTS = ("clause", "part", "seconds", "prompt_tokens", "completion_tokens")


def use_of(step):
    """What became of one reply of the model. For a question this is not known step by step."""
    if step["reply"] is None:
        return "no-reply"
    if "problem" not in step:
        return "replied"
    return "refused" if step["problem"] else "used"


def trace(log, request_id, first, steps):
    """`first` has the facts of the step before the model, `steps` the replies of the model."""
    lines = [first]
    for step in steps:
        facts = {name: step[name] for name in FACTS if name in step}
        lines.append({"step": "model"} | facts | {"result": use_of(step)})
    for line in lines:
        text = " ".join(f"{name}={str(value).replace(' ', '-')}" for name, value in line.items())
        log.info("trace id=%s %s", request_id, text)


async def numbered(log, what, request, work, **facts):
    """Run work(request, note) under a new id. It writes its facts for the log line into `note`."""
    start, more = time.monotonic(), {}
    note = {"id": uuid4().hex[:8], "status": 200} | facts
    try:
        body = await work(request, note)
    except HTTPException as error:
        note["status"], body, more = error.status_code, {"detail": error.detail}, error.headers
    note["seconds"] = round(time.monotonic() - start, 2)
    log.info("%s %s", what, " ".join(f"{name}={value}" for name, value in note.items()))
    headers = {"X-Request-Id": note["id"]} | (more or {})
    return JSONResponse({"id": note["id"]} | body, note["status"], headers)
