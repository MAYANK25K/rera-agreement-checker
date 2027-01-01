"""Answers the questions of "two documents" in two ways: today's checked answer, and the agent loop.

Run by hand: uv run python -m evals.run_agent checked|agent [WORKERS] [SMALL]. SMALL answers only the
first few questions, to read them before the whole run. It needs the database, Ollama, the chat server
and the reranker server. Each row is saved when it is ready. compare_agent.py scores the judged files.
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

from app import llm
from app.ask import RERANK_URL, searcher
from app.checked import checked_answer, prompt
from app.db import connect
from evals.agent import VERSION, agent_answer
from evals.check_labels import read_rows
from evals.compare_questions import TOKENS
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.run import EVALS, documents, git, totals
from evals.run_f import saved_row

GROUP = "two documents"
PROMPTS = ("answer", "proof", "quote_again", "search_again")


def questions(small=None):
    return [r for r in read_rows(EVALS / "questions.csv") if r["group"] == GROUP][:small]


def answer(way, question, search):
    if way == "agent":
        return agent_answer(question, search)
    return checked_answer(question, search(question), search)


def setup(way, workers):
    return {
        "start": f"phase-10-{way}",
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": llm.model_name(),
        "prompt": [prompt(name)[0] for name in PROMPTS] + [VERSION],
        "workers": workers,
    }


def with_totals(result, rows):
    """The rows in the order of their ids, and the counts. Cut-off replies are counted apart."""
    rows = sorted(rows, key=lambda r: r["id"])
    cut = sum(step["reply"] is None for r in rows for step in r["steps"])
    return result | {"totals": totals(rows) | {"cut_off_replies": cut}, "rows": rows}


def main(way, workers="1", small=None):
    chosen, rows, lock = questions(small and int(small)), [], Lock()
    result, tokens = setup(way, int(workers)), read_json(TOKENS)
    path = RESULTS / f"phase-10-answers-{way}{'-small' if small else ''}.json"
    with connect() as conn, ThreadPoolExecutor(int(workers)) as pool:
        search = searcher(conn, list(documents()), RERANK_URL)

        def one(row):
            start = time.time()
            done = saved_row(row, answer(way, row["question"], search), start, tokens)
            with lock:
                rows.append(done)
                write_json(path, with_totals(result, rows))
                print(done["id"], done["status"], done["searches"], done["answer_seconds"])

        list(pool.map(one, chosen))
    print(read_json(path)["totals"])


if __name__ == "__main__":
    main(*sys.argv[1:])
