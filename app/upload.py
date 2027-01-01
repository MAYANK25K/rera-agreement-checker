"""Takes one uploaded PDF or refuses it, always with a message that the user understands.

app/main.py calls it. app/question.py and app/feedback.py read their small bodies with it too, and
questions are counted here. The limits are in app/settings.py.
They protect the computer, so they count all users together and not one by one.
"""

import time
from collections import deque

from fastapi import HTTPException

from app.settings import read_settings

SETTINGS = read_settings()
recent = deque()  # the start times of the checks in the last minute
asked = deque()  # the same for the questions


def count_request(times=recent, what="checks"):
    """Refuse when the last minute is full. A question and a check have their own count."""
    now = time.monotonic()
    while times and now - times[0] > 60:
        times.popleft()
    if len(times) >= SETTINGS[f"{what.upper()}_PER_MINUTE"]:
        message = f"Too many {what} in the last minute. Please try again soon."
        # The page or a script can read there how many seconds to wait.
        raise HTTPException(429, message, {"Retry-After": str(int(times[0] + 61 - now))})
    times.append(now)


async def read_at_most(request, most, too_large):
    """Read the body part by part and stop at the limit, so a huge one never fills the memory."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > most:
            raise HTTPException(413, too_large)
    return bytes(data)


async def read_upload(request):
    most = SETTINGS["MAX_MB"]
    too_large = f"This file is too large. The limit is {most} MB."
    data = await read_at_most(request, most * 1024**2, too_large)
    if not data:
        raise HTTPException(400, "The file is empty. Please choose your agreement as a PDF.")
    # Some programs write a few bytes before this mark, and PDF readers allow that.
    if b"%PDF-" not in data[:1024]:
        raise HTTPException(415, "This file is not a PDF. Please choose a PDF file.")
    return data


def refuse(kind):
    """The message for a file that came in but could not be checked."""
    known = {
        "too many pages": (
            413,
            f"This file is too long. The limit is {SETTINGS['MAX_PAGES']} pages.",
        ),
        "cannot open": (422, "We could not open this PDF. It may be damaged or need a password."),
        "no text": (
            422,
            "We found no text in this PDF. It may be a scan or a photo, which we cannot read yet.",
        ),
    }
    ours = "Something went wrong on our side. Your file was not kept. Please try again."
    raise HTTPException(*known.get(kind, (500, ours)))
