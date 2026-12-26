"""Compares ways to search on the daily questions: by meaning, by words, and both joined.

Run by hand: uv run python -m evals.compare_search meaning words ... It needs the chat server (it
counts tokens), Ollama, and the database with a vector in every piece (uv run python -m app.db).
It never opens evals/hidden. Every name is saved in evals/results/phase-4-search.json; a run
with some names keeps the others. evals/search_scores.py holds the scores.
"""

import json
import sys
from datetime import datetime
from pathlib import Path

from app import llm
from app.db import connect
from app.search import POOL, join_pieces, meaning_search, question_vector, word_search
from evals.check_labels import read_rows
from evals.run import documents, git
from evals.search_methods import (
    BGE,
    bge_search,
    context_pieces,
    hnsw_index,
    meaning_everywhere,
    stopword_index,
    ts_rank_search,
    uses_index,
)
from evals.search_scores import BUDGETS, measure, summarize

EVALS = Path(__file__).parent
OUT = EVALS / "results" / "phase-4-search.json"
# Ways that run on the BM25 index without stop words: the name here, the way in make_methods.
STOP_WAYS = {"words-stop": "words", "meaning+words-stop": "meaning+words"}
# Ways that run on pieces with a context line: saved name -> the way in make_methods.
CONTEXT_WAYS = {
    "context+meaning": "meaning",
    "context+words": "words",
    "context+meaning+words": "meaning+words",
}


def make_methods(conn, docs):
    """Each way is a function (question, vector) -> pieces, best first, at most POOL each list."""

    def meaning(q, v):
        return meaning_search(conn, v, docs, POOL)

    def words(q, v):
        return word_search(conn, q, docs, POOL)

    def ts_rank(q, v):
        return ts_rank_search(conn, q, docs)

    def everywhere(q, v):
        return meaning_everywhere(conn, v)

    def joined(*parts):
        return lambda q, v: join_pieces([part(q, v) for part in parts])

    return {
        "meaning": meaning,
        "words": words,
        "ts-rank": ts_rank,
        "meaning+words": joined(meaning, words),
        "meaning+ts-rank": joined(meaning, ts_rank),
        # A list that appears twice counts twice, so meaning has the weight 2 without new code.
        "meaning-twice+words": joined(meaning, meaning, words),
        "meaning-all": everywhere,
    }


def run_special(name, conn, docs, questions, vectors, tokens):
    """Ways that need set-up first. Returns {saved name: result}."""

    def run(method):
        return summarize(measure(method, questions, vectors, tokens))

    if name == "hnsw":
        with hnsw_index(conn) as build_seconds:
            used = uses_index(conn, vectors[0])
            result = run(make_methods(conn, docs)["meaning-all"])
        return {
            name: result | {"build_seconds": round(build_seconds, 3), "planner_used_index": used}
        }
    if name == "context":
        with context_pieces(conn):
            methods = make_methods(conn, docs)
            return {saved: run(methods[way]) for saved, way in CONTEXT_WAYS.items()}
    if name in STOP_WAYS:
        with stopword_index(conn):
            return {name: run(make_methods(conn, docs)[STOP_WAYS[name]])}
    asked = bge_search(conn, docs, [r["question"] for r in questions])
    return {name: run(lambda q, v: asked(q))}


def main(names):
    conn = connect()
    # Every run starts from the same index state, or word search could give other lists (fix 16).
    conn.execute("VACUUM pieces")
    questions = read_rows(EVALS / "questions.csv")
    docs = list(documents())
    vectors = [question_vector(row["question"]) for row in questions]
    cache = {}

    def tokens(piece):
        # Keyed by the text, because a context line changes the text of a piece with the same id.
        if piece["text"] not in cache:
            cache[piece["text"]] = llm.count_tokens(piece["text"])
        return cache[piece["text"]]

    methods = make_methods(conn, docs)
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"methods": {}}
    for name in names:
        if name in methods:
            results = {name: summarize(measure(methods[name], questions, vectors, tokens))}
        else:
            results = run_special(name, conn, docs, questions, vectors, tokens)
        for saved_name, result in results.items():
            saved["methods"][saved_name] = result
            print(saved_name, {k: v for k, v in result.items() if k != "rows"}, flush=True)
    saved |= {"date": datetime.now().isoformat(timespec="seconds"), "budgets": BUDGETS}
    saved |= {"commit": git("rev-parse", "--short", "HEAD"), "embed_model": llm.EMBED_MODEL}
    saved |= {"token_model": llm.model_name(), "second_embed_model": BGE, "pool": POOL}
    saved["documents"] = docs
    OUT.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
