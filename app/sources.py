"""The title and the official link of each document, from data/sources.csv.

app/main.py puts them next to each checked clause, and app/question.py next to each quote of an
answer, so the user can open the official document and read the words there.
"""

import csv
from functools import cache

from data.get_docs import DATA


@cache
def sources():
    """Each row of the list by its document id. It is read once."""
    with (DATA / "sources.csv").open(encoding="utf-8", newline="") as file:
        return {row["id"]: row for row in csv.DictReader(file)}
