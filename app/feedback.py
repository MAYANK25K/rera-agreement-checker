"""Stores a thumbs up or down for one check in a small CSV file on this computer.

app/main.py calls it, and evals/check_feedback.py reads the file. A person can only pick from fixed
words, so no name and no text of an agreement can get in. The id is the one in the log.
"""

import csv
import os
from datetime import date
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.law_words import protected_rules

FILE = Path(os.environ.get("FEEDBACK_FILE", Path(__file__).parent.parent / "feedback.csv"))
# About 10,000 votes. More than that is not a real user, and the disk must not fill up.
MOST_BYTES = 1_000_000
COLUMNS = ["date", "id", "vote", "clause", "reason"]
# The page has the same words in web/src/words.js.
REASONS = (
    "The result is wrong.",
    "The quote or the page is wrong.",
    "I do not understand the reason.",
    "Something else.",
)


class Vote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[0-9a-f]{8}$")
    up: bool
    clause: Literal["", *protected_rules()] = ""
    reason: Literal["", *REASONS] = ""

    @model_validator(mode="after")
    def down_needs_a_reason(self):
        if not self.up and not self.reason:
            raise ValueError("Please choose a reason.")
        return self


def store(vote):
    new = not FILE.exists()
    if not new and FILE.stat().st_size > MOST_BYTES:
        raise HTTPException(503, "The list of answers is full. Thank you anyway.")
    row = [date.today().isoformat(), vote.id, "up" if vote.up else "down", vote.clause, vote.reason]
    with FILE.open("a", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows([COLUMNS, row] if new else [row])
