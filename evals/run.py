"""Runs one starting point on the daily questions and saves every answer with its time.

Run by hand: uv run python -m evals.run a   (or b). It needs the chat server on port 8080,
and B also needs Ollama. It never opens evals/hidden. evals/judge.py marks the answers later.
A: whole documents, as many as fit. B: fixed pieces, one embedding model, top 5.
"""

import json
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from app import answer, llm
from app.cut import fixed_pieces
from app.search import TOP, embed_pieces, search
from data.get_docs import DATA, read_pages
from evals.check_labels import read_rows, squeeze
from evals.metrics import mrr, recall_at_k

EVALS = Path(__file__).parent
WINDOW = 32768
# Room for the question and an answer of up to 700 tokens, with some to spare.
ROOM = 1500
# A found piece is right when it holds 30 letters in a row of a label quote.
OVERLAP = 30


def documents():
    """Page text of every document, except those that a newer one replaces as a whole."""
    parts = [
        p.strip() for row in read_rows(DATA / "sources.csv") for p in row["replaces"].split(";")
    ]
    whole = {part for part in parts if part and ":" not in part}
    files = sorted((DATA / "text").glob("*.txt"))
    return {file.stem: read_pages(file) for file in files if file.stem not in whole}


def page_texts(doc, pages):
    return [{"doc": doc, "page": n, "text": text} for n, text in pages.items()]


def fit_documents(docs):
    """Smallest documents first until the window is full. This puts the most documents in,
    and it does not look at the questions, so it cannot favour them."""
    size = {doc: llm.count_tokens(answer.numbered(page_texts(doc, p))) for doc, p in docs.items()}
    used = llm.count_tokens(answer.RULES) + ROOM
    chosen = []
    for doc in sorted(size, key=size.get):
        if used + size[doc] <= WINDOW:
            chosen.append(doc)
            used += size[doc]
    return chosen


def label_sources(row):
    ends = ("", "_2")
    return [
        (row["doc" + e], row["page" + e], squeeze(row["quote" + e])) for e in ends if row["doc" + e]
    ]


def is_right(piece, sources):
    text = squeeze(piece["text"])
    for doc, page, quote in sources:
        if piece["doc"] == doc and str(piece["page"]) == page:
            # Every start, because a cut can fall anywhere inside the quote.
            starts = range(max(1, len(quote) - OVERLAP + 1))
            if any(quote[n : n + OVERLAP] in text for n in starts):
                return True
    return False


def ask(row, texts, search_seconds=0.0):
    start = time.time()
    text, usage = answer.answer(row["question"], texts)
    return {
        "id": row["id"],
        "group": row["group"],
        "question": row["question"],
        "answer": text,
        "refused": answer.refused(text),
        "search_seconds": round(search_seconds, 2),
        "answer_seconds": round(time.time() - start, 1),
        "prompt_tokens": usage["prompt_tokens"],
        "answer_tokens": usage["completion_tokens"],
    }


def run_a(questions):
    docs = documents()
    chosen = fit_documents(docs)
    texts = [t for doc in chosen for t in page_texts(doc, docs[doc])]
    rows = []
    for row in questions:
        rows.append(
            ask(row, texts) | {"source_given": row["doc"] in chosen if row["doc"] else None}
        )
        print(row["id"], rows[-1]["answer_seconds"], flush=True)
    return {"documents": chosen}, rows


def run_b(questions):
    pieces = [p for doc, pages in documents().items() for p in fixed_pieces(doc, pages)]
    vectors = embed_pieces(pieces)
    rows = []
    for row in questions:
        start = time.time()
        places = search(row["question"], vectors)
        found = [pieces[n] for n in places]
        result = ask(row, found, time.time() - start)
        right = [n for n, piece in enumerate(pieces) if is_right(piece, label_sources(row))]
        rows.append(result | {"found": places, "right": right, "texts": found})
        print(row["id"], result["answer_seconds"], flush=True)
    return {"pieces": len(pieces), "embed_model": llm.EMBED_MODEL}, rows


def totals(rows):
    """Code checks only. Right facts need the judge, which runs later."""
    outside = [r for r in rows if r["group"] == "not in the documents"]
    inside = [r for r in rows if r["group"] != "not in the documents"]
    seconds = sorted(r["search_seconds"] + r["answer_seconds"] for r in rows)
    result = {
        "questions": len(rows),
        "refused_outside_documents": f"{sum(r['refused'] for r in outside)}/{len(outside)}",
        "refused_inside_documents": f"{sum(r['refused'] for r in inside)}/{len(inside)}",
        "median_seconds": round(statistics.median(seconds), 1),
        "slowest_5_percent_seconds": seconds[int(0.95 * (len(seconds) - 1))],
        "mean_prompt_tokens": round(statistics.mean(r["prompt_tokens"] for r in rows)),
    }
    scored = [(r["found"], set(r["right"])) for r in rows if r.get("right")]
    if scored:
        result["searched"] = len(scored)
        result[f"recall_at_{TOP}"] = round(
            statistics.mean(recall_at_k(f, w, TOP) for f, w in scored), 3
        )
        result["mrr"] = round(mrr(scored), 3)
    return result


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def main(start):
    questions = read_rows(EVALS / "questions.csv")
    setup, rows = {"a": run_a, "b": run_b}[start](questions)
    result = {
        "start": start,
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": answer.VERSION,
        **setup,
        "totals": totals(rows),
        "rows": rows,
    }
    path = EVALS / "results" / f"phase-2-{start}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
