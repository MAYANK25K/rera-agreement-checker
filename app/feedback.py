"""Stores a thumbs up or down for one check or one answer in a small CSV file on this computer.

app/main.py calls it, and evals/check_feedback.py reads the file. A person can only pick from fixed
words, so no name, no text of an agreement and no question can get in. The id is the one in the log.
"""

import csv
import os
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.law_words import protected_rules
from app.upload import read_at_most

FILE = Path(os.environ.get("FEEDBACK_FILE", Path(__file__).parent.parent / "feedback.csv"))
# About 10,000 votes. More than that is not a real user, and the disk must not fill up.
MOST_BYTES = 1_000_000
# A vote needs about 200 bytes. The refusal never repeats what was sent.
MOST_VOTE_BYTES = 2000
NO_VOTE = "We could not read this vote. Please choose one of the given reasons."
# Votes that each finished check or answer may still get. Only the last ones are kept, and no restart.
VOTES_EACH, MOST_OPEN = 3, 1000
open_ids = {}
COLUMNS = ["date", "id", "vote", "clause", "reason"]
# The page has the same words in web/src/words.js.
REASONS = (
    "The result is wrong.",
    "The quote or the page is wrong.",
    "I do not understand the reason.",
    "Something else.",
)
# Other words on purpose: so the list of the owner shows that the vote is about an answer.
ANSWER_REASONS = (
    "The answer is wrong.",
    "A quote or a page of the answer is wrong.",
    "I do not understand the answer.",
    "Something else about the answer.",
)


class Vote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[0-9a-f]{8}$")
    up: bool
    clause: Literal["", *protected_rules()] = ""
    reason: Literal["", *REASONS, *ANSWER_REASONS] = ""

    @model_validator(mode="after")
    def down_needs_a_reason(self):
        if not self.up and not self.reason:
            raise ValueError("Please choose a reason.")
        return self


async def read_vote(request):
    data = await read_at_most(request, MOST_VOTE_BYTES, "This vote is too long.")
    try:
        return Vote.model_validate_json(data)
    except ValidationError:
        raise HTTPException(422, NO_VOTE) from None


def open_votes(request_id):
    """A vote needs a real result. So the limits for checks and questions also limit the votes."""
    open_ids[request_id] = VOTES_EACH
    if len(open_ids) > MOST_OPEN:
        del open_ids[next(iter(open_ids))]  # the oldest


def store(vote):
    if not open_ids.get(vote.id):
        raise HTTPException(
            409, "We do not know this result any more, or it has its votes already."
        )
    new = not FILE.exists()
    if not new and FILE.stat().st_size > MOST_BYTES:
        raise HTTPException(503, "The list of answers is full. Thank you anyway.")
    row = [date.today().isoformat(), vote.id, "up" if vote.up else "down", vote.clause, vote.reason]
    open_ids[vote.id] -= 1
    with FILE.open("a", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows([COLUMNS, row] if new else [row])
