"""Saves the 50 closest pieces (by meaning) for every daily question: the list a reranker reads.

Run by hand: uv run python -m evals.make_pool. It needs Ollama (to embed the questions) and the
database with vectors. It never opens evals/hidden. The first 40 pieces must equal the lists of
phase 4 (phase-4-c.json), which is checked and printed, so the 50 are the same search made longer.
"""

import json
from pathlib import Path

from app.db import connect
from app.search import POOL, RERANK_POOL, meaning_search, question_vector
from evals.check_labels import read_rows
from evals.run import documents

RESULTS = Path(__file__).parent / "results"


def same_start(old_ids, new_ids):
    """True when the longer list begins with the shorter one."""
    return new_ids[: len(old_ids)] == old_ids


def main():
    saved = json.loads((RESULTS / "phase-4-c.json").read_text(encoding="utf-8"))
    old = {r["id"]: r["found"] for r in saved["rows"]}
    docs, rows = list(documents()), []
    with connect() as conn:
        for row in read_rows(Path(__file__).parent / "questions.csv"):
            found = meaning_search(conn, question_vector(row["question"]), docs, RERANK_POOL)
            rows.append(
                {"id": row["id"], "group": row["group"], "found": [p["id"] for p in found]}
                | {"scores": [round(p["score"], 4) for p in found]}
            )
    different = [r["id"] for r in rows if not same_start(old[r["id"]][:POOL], r["found"])]
    print(f"{len(rows)} questions, first {POOL} differ from phase 4 in: {different}")
    out = {"pool": RERANK_POOL, "first_40_differ_in": different, "rows": rows}
    (RESULTS / "phase-5-pool.json").write_text(json.dumps(out, ensure_ascii=False) + "\n", "utf-8")


if __name__ == "__main__":
    main()
