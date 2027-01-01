"""Searches the pieces by late interaction: one vector per word piece, not one per text.

Run by hand: uv run --group rerank python -m evals.late_search PIECES [DEVICE] [SMALL]. DEVICE is cpu or
cuda. SMALL reads only that many pieces and questions, to see the time first. Each word of the question
looks for its best word in the text, and the best scores are added up. It saves the first 50 pieces
per question in phase-10-late.json; evals/compare_late.py scores them.
"""

import sys
import time

from app.search import RERANK_POOL
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, write_json
from evals.make_links import searched_pieces
from evals.run import EVALS

# 149M weights, Apache 2.0, English, 0.6 GB: https://huggingface.co/lightonai/LateOn
MODEL = "lightonai/LateOn"
# The model card says 300 and 32. Our longest pieces have more, and a cut text would lose its end.
LONGEST_PIECE, LONGEST_QUESTION = 1024, 64


def load(device):
    from sentence_transformers import MultiVectorEncoder

    model = MultiVectorEncoder(MODEL, device=device)
    knobs = model[0]
    knobs.document_length, knobs.query_length = LONGEST_PIECE, LONGEST_QUESTION
    return model


def first_pieces(scores, ids, most=RERANK_POOL):
    """Piece ids, best score first. A tie keeps the order of the texts, because sorted() is stable."""
    order = sorted(range(len(ids)), key=lambda n: scores[n], reverse=True)
    return [ids[n] for n in order[:most]]


def main(path, device="cpu", small=None):
    small = small and int(small)
    pieces, rows = searched_pieces(path)[:small], read_rows(EVALS / "questions.csv")[:small]
    model, start = load(device), time.time()
    texts = model.encode_document([p["text"] for p in pieces], batch_size=8)
    text_seconds, start = time.time() - start, time.time()
    scores = model.similarity(model.encode_query([r["question"] for r in rows]), texts)
    question_seconds, ids = time.time() - start, [p["id"] for p in pieces]
    result = {
        "model": MODEL,
        "device": device,
        "lengths": [LONGEST_PIECE, LONGEST_QUESTION],
        "pieces": len(pieces),
        "vectors": sum(len(t) for t in texts),
        "longest_piece_vectors": max(len(t) for t in texts),
        "seconds_for_all_pieces": round(text_seconds, 1),
        "seconds_for_all_questions": round(question_seconds, 1),
        "rows": [
            {"id": r["id"], "found": first_pieces(s, ids)}
            for r, s in zip(rows, scores.tolist(), strict=True)
        ],
    }
    write_json(RESULTS / f"phase-10-late{'-small' if small else ''}.json", result)
    print({k: v for k, v in result.items() if k != "rows"})


if __name__ == "__main__":
    main(*sys.argv[1:])
