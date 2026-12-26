"""Shows two failures of meaning search and picks a limit for "not found".

Run by hand after evals/compare_search.py: uv run python -m evals.search_failures. It needs Ollama
and the database. It never opens evals/hidden. 1) A question that is only a paper name, such as
"Order 38/2022", does not find that paper by meaning. 2) Meaning search always returns pieces, also
for questions that the documents cannot answer. 3) The limit is chosen on one half of the questions
and reported on the other half, then the halves swap, so no limit is judged on its own questions.
"""

import json
import re
from pathlib import Path

from app.db import connect
from app.search import join_pieces, meaning_search, question_vector, word_search
from evals.check_labels import read_rows
from evals.search_methods import context_pieces

RESULTS = Path(__file__).parent / "results"
PAPER = re.compile(r"^(order|circular)-0*(\d+[a-z]?)-(\d{4})$")
PHRASES = ("{}", "What does {} say?")
OUTSIDE = "not in the documents"


def paper_name(doc_id):
    """order-38-2022 -> "Order 38/2022". Acts, rules and FAQs have no such name: None."""
    found = PAPER.match(doc_id)
    return f"{found[1].capitalize()} {found[2]}/{found[3]}" if found else None


def name_test(conn, docs):
    """For each paper, does a question that is only its name bring a piece of that paper into the
    first five? Returns {phrase: {way: "n/total"}}."""
    papers = {doc: paper_name(doc) for doc in docs if paper_name(doc)}
    out = {}
    for phrase in PHRASES:
        hits = {"meaning": 0, "words": 0, "meaning+words": 0}
        for doc, name in papers.items():
            question = phrase.format(name)
            lists = {
                "meaning": meaning_search(conn, question_vector(question), docs, 40),
                "words": word_search(conn, question, docs, 40),
            }
            lists["meaning+words"] = join_pieces(list(lists.values()))
            for way, found in lists.items():
                hits[way] += any(piece["doc"] == doc for piece in found[:5])
        out[phrase] = {way: f"{n}/{len(papers)}" for way, n in hits.items()}
    return out


def split_halves(refuse, answer):
    """Two halves, each as (refuse rows, answer rows). Each kind is sorted by id and shared
    out by turns, so both halves hold both kinds."""
    kinds = [sorted(rows, key=lambda r: r["id"]) for rows in (refuse, answer)]
    return tuple(tuple(rows[start::2] for rows in kinds) for start in (0, 1))


def rates(limit, refuse_scores, answer_scores):
    """(share of refuse questions that fall below the limit, share of answer questions at or above)."""
    refused = sum(score < limit for score in refuse_scores) / len(refuse_scores)
    kept = sum(score >= limit for score in answer_scores) / len(answer_scores)
    return refused, kept


def pick_limit(refuse_scores, answer_scores):
    """The score that gives the best mean of both rates. A tie goes to the lowest, which keeps
    more answers. Only scores that really occurred are tried."""
    candidates = sorted({*refuse_scores, *answer_scores})
    return max(candidates, key=lambda c: (sum(rates(c, refuse_scores, answer_scores)), -c))


def not_found_limits(rows):
    """Choose on one half, report on the other, both ways. rows: id, group, sourced, top_score."""
    refuse = [r for r in rows if r["group"] == OUTSIDE]
    answer = [r for r in rows if r["sourced"]]
    halves = split_halves(refuse, answer)
    folds = []
    for choose, report in (halves, halves[::-1]):
        scores = [[r["top_score"] for r in part] for part in (*choose, *report)]
        limit = pick_limit(scores[0], scores[1])
        folds.append(
            {
                "limit": limit,
                "on_chosen_half": rates(limit, scores[0], scores[1]),
                "on_other_half": rates(limit, scores[2], scores[3]),
                "refuse_questions": [len(choose[0]), len(report[0])],
                "answer_questions": [len(choose[1]), len(report[1])],
            }
        )
    # The limit for the app comes from all questions, which is less noisy than half of them. Its own
    # rates are too good, because the same questions chose it; the two folds above are the honest ones.
    scores = [[r["top_score"] for r in kind] for kind in (refuse, answer)]
    limit = pick_limit(*scores)
    return {"folds": folds, "all": {"limit": limit, "rates": rates(limit, *scores)}}


def always_something(conn, docs, rows):
    """The best meaning piece of each question that the documents cannot answer."""
    questions = {r["id"]: r for r in read_rows(Path(__file__).parent / "questions.csv")}
    out = []
    for row in rows:
        if row["group"] == OUTSIDE:
            question = questions[row["id"]]["question"]
            best = meaning_search(conn, question_vector(question), docs, 1)[0]
            out.append(
                {"id": row["id"], "question": question, "doc": best["doc"], "page": best["page"]}
                | {"cosine": round(best["score"], 3)}
            )
    return out


def main():
    saved = json.loads((RESULTS / "phase-4-search.json").read_text(encoding="utf-8"))
    docs, conn = saved["documents"], connect()
    conn.execute("VACUUM pieces")  # same index state as the comparison (fix 16)
    meaning_rows = saved["methods"]["meaning"]["rows"]
    result = {
        "names": name_test(conn, docs),
        "returns_something": always_something(conn, docs, meaning_rows),
    }
    # Phase 3 left the context line for this phase: with it, the name of a paper is in all its pieces.
    with context_pieces(conn):
        result["names_with_context_line"] = name_test(conn, docs)
    for way in ("meaning", "words"):
        result[f"limit_{way}"] = not_found_limits(saved["methods"][way]["rows"])
    path = RESULTS / "phase-4-failures.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "returns_something"}, indent=1))


if __name__ == "__main__":
    main()
