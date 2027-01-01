"""Takes one uploaded PDF or refuses it, always with a message that the user understands.

app/main.py calls it, and app/question.py uses its count. The limits are in app/settings.py.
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
