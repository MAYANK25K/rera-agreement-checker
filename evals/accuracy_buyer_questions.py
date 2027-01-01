"""Searches with stored buyer questions: a piece is found by its own text or by a question it answers.

Run by hand: uv run python -m evals.accuracy_buyer_questions PIECES [QUESTIONS]. It needs only Ollama.
The stored questions are in phase-10-training-raw.jsonl; the answer model wrote them from one piece each,
without sight of a test question. The first 50 pieces per question go to evals/accuracy_rerank.py.
For the daily questions it also checks that the search without them gives the lists of phase 5.
"""

import sys
from pathlib import Path

from app.quotes import quote_problem
from app.search import RERANK_POOL, cosine, embed_pieces, question_vector
from evals.accuracy_rerank import DAILY
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.make_links import searched_pieces
from evals.make_training_questions import RAW, read_lines
from evals.run import EVALS

# Stored questions get the document form (no task line), chosen before any score was seen:
# 1. They stand on the side of the pieces. The model was trained to compare a question with the task
#    line to a text without it.
# 2. A piece takes the best of two similarities, so both must be on one scale. Two texts with the
#    same task line look alike for that reason alone, and the piece's own text would hardly count.
FORM = "document form, without the task line"


def stored_questions(lines, by_id):
    """Every question whose quote stands in its piece. The training dropped more of them, such as
    those close to a test question. Here they stay, or the pieces with a label would be worse off."""
    return [
        {"id": line["piece"], "text": row["question"]}
        for line in lines
        for row in line["questions"] or []
        if not quote_problem(row["quote"], by_id[line["piece"]]["text"])
    ]


def best_pieces(asked, ids, vectors):
    """The first 50 (piece id, similarity). A piece can have several vectors, and its best counts."""
    best = {}
    for piece_id, vector in zip(ids, vectors, strict=True):
        best[piece_id] = max(best.get(piece_id, -1), cosine(asked, vector))
    return sorted(best.items(), key=lambda pair: pair[1], reverse=True)[:RERANK_POOL]


def search_all(asked, entries, vectors):
    """asked: {question id: vector}. entries: what each vector belongs to, a piece or its question."""
    ids, rows = [e["id"] for e in entries], []
    for question_id, vector in asked.items():
        ranked = best_pieces(vector, ids, vectors)
        found, scores = [i for i, _ in ranked], [round(s, 4) for _, s in ranked]
        rows.append({"id": question_id, "found": found, "scores": scores})
    return rows


def same_lists(rows, old_rows):
    """How many questions have the same 50 pieces as before, in the same order or in any order."""
    old = {r["id"]: r["found"] for r in old_rows}
    return {
        "questions": len(rows),
        "same_order": sum(r["found"] == old[r["id"]] for r in rows),
        "same_pieces": sum(set(r["found"]) == set(old[r["id"]]) for r in rows),
    }


def main(path, asked_file=DAILY):
    pieces = searched_pieces(path)
    stored = stored_questions(read_lines(RAW), {p["id"]: p for p in pieces})
    texts, questions = embed_pieces(pieces), embed_pieces(stored)
    asked = {r["id"]: question_vector(r["question"]) for r in read_rows(EVALS / asked_file)}
    result = {"questions": asked_file, "stored_questions": len(stored), "form": FORM}
    daily = asked_file == DAILY
    if daily:
        plain = search_all(asked, pieces, texts)
        old = read_json(RESULTS / "phase-5-pool.json")["rows"]
        result["plain_list_against_phase_5"] = same_lists(plain, old)
    print(result)
    result["rows"] = search_all(asked, pieces + stored, texts + questions)
    start = "accuracy" if daily else f"accuracy-{Path(asked_file).stem}"
    write_json(RESULTS / f"{start}-buyer-questions.json", result)


if __name__ == "__main__":
    main(*sys.argv[1:])
