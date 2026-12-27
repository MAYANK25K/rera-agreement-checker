"""Marks for each saved answer whether its quotes support what it says.

Run by hand: uv run python -m evals.judge_quotes ANSWERS [WORKERS] [PIECES]. The chat server must run
the judge model, as for evals/judge.py. Code finds the real quotes first, so a made-up quote supports
nothing. It writes "support" into the same file. Without a PIECES file it reads the database.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import llm
from app.checked import prompt
from app.replaced import load_rows
from evals.compare_rerank import read_json, write_json
from evals.judge import FORM
from evals.quote_failures import piece_texts
from evals.quote_measures import NOWHERE, answer_facts

VERSION, RULES = prompt("support")


def ask(question, answer, quotes):
    listed = "\n".join(f'- "{quote}"' for quote in quotes)
    text = f"Question: {question}\n\nAnswer:\n{answer}\n\nQuotes:\n{listed}"
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": text}]
    reply = llm.chat(messages, max_tokens=600, response_format=FORM)[0]
    try:
        return json.loads(reply)
    except ValueError:
        # A reason that never ends. One such reply must not lose the other 109 marks.
        return {"reason": "Code: the judge did not finish its reply.", "pass": False}


def support(row, pieces, rows):
    """None for a refusal, because it states no rule."""
    if row["refused"]:
        return None
    facts = answer_facts(row, [pieces[t["id"]] for t in row["texts"]], rows)
    quotes = [q["quote"] for q in facts["quotes"] if q["place"] != NOWHERE]
    if not quotes:
        return {"reason": "Code: the answer has no real quote.", "pass": False}
    return ask(row["question"], row["answer"], quotes)


def main(path, workers="1", source="db"):
    saved, rows = read_json(path), load_rows()
    judge = llm.model_name()
    if judge == saved["model"]:
        raise SystemExit(f"{judge} wrote the answers, so it must not judge them.")
    pieces = piece_texts(saved, source)
    with ThreadPoolExecutor(int(workers)) as pool:
        marks = list(pool.map(lambda r: support(r, pieces, rows), saved["rows"]))
    for row, mark in zip(saved["rows"], marks, strict=True):
        row["support"] = mark
    saved["support_judge"] = {"model": judge, "prompt": VERSION}
    write_json(path, saved)
    given = [m["pass"] for m in marks if m]
    print(f"{Path(path).name}: quotes support {sum(given)} of {len(given)} answers")


if __name__ == "__main__":
    main(*sys.argv[1:])
