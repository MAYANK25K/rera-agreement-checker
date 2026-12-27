"""The one door for a question: find the clauses, write the answer, prove it, check every quote.

The later phases (the page of phase 9, the attacks of phase 11) call ask(). It does what the
measured default does: 50 pieces by meaning, the Qwen3 reranker keeps 8, then app/checked.py.
It needs the database, Ollama and the reranker server (RERANK_URL, else port 8081).
"""

import csv

from app.checked import checked_answer
from app.db import setting
from app.rerank import rerank, server_scorer
from app.search import RERANK_POOL, meaning_search, question_vector
from data.get_docs import DATA

KEEP = 8
RERANK_URL = setting("RERANK_URL", "http://127.0.0.1:8081/rerank")
# Kept by the rule written before the judge ran: more right answers, fewer confident wrong (fix 37).
SEARCH_AGAIN = True


def left_out():
    """Documents that a newer one replaces as a whole. Search leaves them out since phase 2."""
    with (DATA / "sources.csv").open(encoding="utf-8", newline="") as file:
        parts = [p.strip() for row in csv.DictReader(file) for p in row["replaces"].split(";")]
    # "doc: clause" replaces only a part, so that document stays.
    return {part for part in parts if part and ":" not in part}


def searched_documents():
    names = {file.stem for file in (DATA / "text").glob("*.txt")}
    return sorted(names - left_out())


def searcher(conn, docs, url=RERANK_URL):
    """A search that takes words and gives the best KEEP clauses, best first."""
    scorer = server_scorer(url)

    def search(words):
        found = meaning_search(conn, question_vector(words), docs, RERANK_POOL)
        return rerank(words, found, scorer, KEEP)

    return search


def ask(question, conn, docs=None, url=RERANK_URL):
    """The checked answer of app/checked.py: status, answer text, clauses, searches and steps."""
    search = searcher(conn, searched_documents() if docs is None else docs, url)
    return checked_answer(question, search(question), search if SEARCH_AGAIN else None)
