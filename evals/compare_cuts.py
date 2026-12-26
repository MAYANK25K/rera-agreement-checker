"""Compares the ways to cut on the daily questions, with the same token budget for each way.

Run by hand: uv run python -m evals.compare_cuts fixed clause ... It needs the chat server (it
counts tokens) and Ollama (vectors). It never opens evals/hidden. The score does not depend on
the size of a piece: does every label quote reach the model whole, inside the budget?
"""

import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from app import llm
from app.cut import (
    child_pieces,
    clause_pieces,
    fixed_pieces,
    heading_pieces,
    is_clause,
    structured_pieces,
    with_context,
)
from app.read_pdf import clean
from app.search import embed_pieces, question_vector, top_k
from data.get_docs import DATA
from evals.check_labels import read_rows
from evals.metrics import fill_budget, label_sources, quotes_reached
from evals.run import documents, git

EVALS = Path(__file__).parent
OUT = EVALS / "results" / "phase-3-cuts.json"
# 1,500 is about what the five pieces of starting point B used. 3,000 shows if more room helps.
BUDGETS = (1500, 3000)
CUTS = {
    "fixed": lambda doc, pages: fixed_pieces(doc, pages),
    "fixed-clean": lambda doc, pages: fixed_pieces(doc, clean(pages)),
    "heading": heading_pieces,
    "clause": clause_pieces,
    # Experiments with the size limit of a clause piece. MOST in app/cut.py is 2,000 letters.
    "clause-1500": lambda doc, pages: structured_pieces(doc, pages, is_clause, most=1500),
    "clause-3000": lambda doc, pages: structured_pieces(doc, pages, is_clause, most=3000),
}


def titles():
    rows = read_rows(DATA / "sources.csv")
    return {r["id"]: f"{r['title']} ({r['date']})" if r["date"] else r["title"] for r in rows}


def pieces_for(method, docs):
    """Return (pieces to search, pieces to send). Only "child" searches other pieces than it sends."""
    name, _, extra = method.partition("+")
    cut = CUTS["clause" if name == "child" else name]
    sent = [piece for doc, pages in docs.items() for piece in cut(doc, pages)]
    children = child_pieces(sent) if name == "child" else None
    if extra == "context":
        title = titles()
        sent = [p | {"text": with_context(p, title[p["doc"]])} for p in sent]
        if children:
            children = [p | {"text": with_context(p, title[p["doc"]])} for p in children]
    return children or sent, sent


def ranked_sent(places, searched, sent):
    """Sent pieces in the order of the search. Two children of one clause send it once."""
    if searched is sent:
        return [sent[n] for n in places]
    order = dict.fromkeys(searched[n]["parent"] for n in places)
    return [sent[n] for n in order]


def measure(method, docs, questions, vectors_of_questions):
    searched, sent = pieces_for(method, docs)
    for piece in sent:
        piece["tokens"] = llm.count_tokens(piece["text"])
    vectors = embed_pieces(searched)
    rows = []
    for row, q_vector in zip(questions, vectors_of_questions, strict=True):
        ranked = ranked_sent(top_k(q_vector, vectors, len(vectors)), searched, sent)
        sources = label_sources(row)
        reached = {b: quotes_reached(fill_budget(ranked, b), sources) for b in BUDGETS}
        rows.append({"id": row["id"], "group": row["group"], "reached": reached})
    return {
        "pieces_searched": len(searched),
        "pieces_sent": len(sent),
        "median_tokens_per_sent_piece": statistics.median(p["tokens"] for p in sent),
        # No search here: is every quote of a question whole inside some piece at all?
        "quotes_whole_in_one_piece": count(
            questions, lambda q: quotes_reached(sent, label_sources(q))
        ),
        **{f"reached_{b}": count(rows, lambda r, b=b: r["reached"][b]) for b in BUDGETS},
        f"by_group_{BUDGETS[0]}": by_group(rows, BUDGETS[0]),
        "rows": rows,
    }


def count(rows, test):
    """ "n/total" for the rows that pass a test."""
    return f"{sum(bool(test(r)) for r in rows)}/{len(rows)}"


def by_group(rows, budget):
    groups = defaultdict(list)
    for row in rows:
        groups[row["group"]].append(row["reached"][budget])
    return {group: f"{sum(r)}/{len(r)}" for group, r in groups.items()}


def main(methods):
    questions = [row for row in read_rows(EVALS / "questions.csv") if label_sources(row)]
    q_vectors = [question_vector(row["question"]) for row in questions]
    saved = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"methods": {}}
    for method in methods:
        result = measure(method, documents(), questions, q_vectors)
        saved["methods"][method] = result
        print(method, {k: v for k, v in result.items() if k != "rows"}, flush=True)
    saved |= {"date": datetime.now().isoformat(timespec="seconds"), "budgets": BUDGETS}
    saved |= {"commit": git("rev-parse", "--short", "HEAD"), "embed_model": llm.EMBED_MODEL}
    saved["token_model"] = llm.model_name()
    OUT.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
