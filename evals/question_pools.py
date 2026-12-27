"""Makes the pool of 50 pieces for every phase 6 way and every daily question, and saves them.

evals/compare_questions.py calls make_pools (step "pools"). It needs Ollama for the vectors and the
database for the searches. The baseline is the original question searched again; it is compared with
phase-5-pool.json, so a drift of the embedding model would show.
"""

from app import llm
from app.db import connect
from app.search import RERANK_POOL, TASK, meaning_search, word_search
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.question_methods import (
    NAMED_PIECES,
    filter_docs,
    join_cut,
    named_docs,
    search_texts,
    take_turns,
)
from evals.run import DATA, EVALS, documents

POOLS = RESULTS / "phase-6-pools.json"
JOINED = ("rewrite", "versions", "step_back", "imagined_answer")


def embed_all(jobs):
    """One vector per (text, kind); a query gets the model's task line, a document does not."""
    lines = [f"Instruct: {TASK}\nQuery:{t}" if kind == "query" else t for t, kind in jobs]
    return [v for n in range(0, len(lines), 32) for v in llm.embed(lines[n : n + 32])]


def ids(found):
    return [p["id"] for p in found]


def question_pools(conn, row, outputs, vectors, docs, dates):
    """vectors: the original question first, then one per text of search_texts, in that order."""
    texts, rest = search_texts(outputs), iter(vectors[1:])
    lists = {
        m: [ids(meaning_search(conn, next(rest), docs, RERANK_POOL)) for _ in t]
        for m, t in texts.items()
    }
    base = ids(meaning_search(conn, vectors[0], docs, RERANK_POOL))
    pools = {"baseline": base} | {
        m: join_cut([base, *lists[m]]) if m in lists else base for m in JOINED
    }
    # A split takes turns over its parts until 50 different pieces, so its pool is as large as the
    # others even when two parts find the same pieces. Each part keeps its own pieces for the reranker.
    pools["split"] = take_turns(lists["split"])[:RERANK_POOL] if "split" in lists else base
    kept = set(pools["split"])
    parts = zip(texts.get("split", []), lists.get("split", []), strict=True)
    split = [{"text": t, "ids": [i for i in found if i in kept]} for (t, _), found in parts]
    chosen = filter_docs(outputs.get("filters"), docs, dates)
    pools["filters"] = (
        join_cut([base, ids(meaning_search(conn, vectors[0], chosen, RERANK_POOL))])
        if chosen
        else base
    )
    extra = router_list(conn, row["question"], outputs, vectors[0], docs)
    pools["router"] = join_cut([base, extra]) if extra else base
    return pools, split


def router_list(conn, question, outputs, vector, docs):
    """Code first: a paper named in the question. Then the model's route; "law" and "outside" change nothing."""
    named = named_docs(question, docs)
    route = (outputs.get("route") or {}).get("route")
    if named:
        return ids(meaning_search(conn, vector, named, NAMED_PIECES))
    if route == "process":
        return ids(meaning_search(conn, vector, ["faq-website"], NAMED_PIECES))
    return ids(word_search(conn, question, docs, RERANK_POOL)) if route == "paper" else []


def make_pools(outputs):
    rows = read_rows(EVALS / "questions.csv")
    docs = list(documents())
    dates = {r["id"]: r["date"] for r in read_rows(DATA / "sources.csv")}
    jobs = [
        [(r["question"], "query")] + [j for t in search_texts(outputs[r["id"]]).values() for j in t]
        for r in rows
    ]
    vectors = embed_all([j for job in jobs for j in job])
    saved, start = [], 0
    with connect() as conn:
        for r, job in zip(rows, jobs, strict=True):
            mine, start = vectors[start : start + len(job)], start + len(job)
            pools, split = question_pools(conn, r, outputs[r["id"]], mine, docs, dates)
            saved.append({"id": r["id"], "group": r["group"], "pools": pools, "split": split})
    old = {r["id"]: r["found"] for r in read_json(RESULTS / "phase-5-pool.json")["rows"]}
    differ = [s["id"] for s in saved if s["pools"]["baseline"] != old[s["id"]]]
    print(f"{len(vectors)} vectors; baseline differs from phase-5-pool.json in {differ}")
    write_json(POOLS, {"pool": RERANK_POOL, "baseline_differs": differ, "rows": saved})
