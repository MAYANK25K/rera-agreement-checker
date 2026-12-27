"""Lets the chat model write training questions from the pieces, for the embedding model.

Run by hand: uv run python -m evals.make_training_questions PIECES [WORKERS] [SMALL]. It needs the chat
server. The model sees one piece and never a test question. Every reply is one line in
phase-10-training-raw.jsonl, added when it comes, so a stopped run goes on where it was.
evals/training_data.py checks the questions afterwards.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from app import llm
from app.answer_form import schema
from evals.compare_rerank import RESULTS
from evals.make_links import searched_pieces

RAW = RESULTS / "phase-10-training-raw.jsonl"
PROMPT = Path(__file__).parent / "prompts" / "training_questions.txt"
VERSION, RULES = PROMPT.read_text(encoding="utf-8").split("\n", 1)
# Three questions with their quotes. Quotes are short parts of one sentence.
MOST_TOKENS = 600
# Shorter pieces are headings.
SHORTEST = 150


def form():
    text = {"type": "string", "maxLength": 300}
    question = schema("question", {"question": text, "quote": text})["json_schema"]["schema"]
    return schema("questions", {"questions": {"type": "array", "maxItems": 3, "items": question}})


def read_lines(path):
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()] if path.exists() else []


def write_questions(piece):
    """One saved line. `questions` is None for a reply that was cut off."""
    talk = [{"role": "system", "content": RULES}, {"role": "user", "content": piece["text"]}]
    text, usage = llm.chat(talk, max_tokens=MOST_TOKENS, response_format=form())
    try:
        questions = json.loads(text)["questions"]
    except ValueError:
        questions = None
    return {"piece": piece["id"], "prompt": VERSION, "questions": questions, "usage": usage}


def main(path, workers="1", small=None, out=RAW):
    done = {line["piece"] for line in read_lines(out)}
    todo = [p for p in searched_pieces(path) if len(p["text"]) >= SHORTEST and p["id"] not in done]
    lock = Lock()

    def one(piece):
        line = json.dumps(write_questions(piece), ensure_ascii=False)
        with lock, out.open("a", encoding="utf-8", newline="\n") as file:
            file.write(line + "\n")

    with ThreadPoolExecutor(int(workers)) as pool:
        list(pool.map(one, todo[: small and int(small)]))
    lines = read_lines(out)
    cut = sum(line["questions"] is None for line in lines)
    print(f"{len(lines)} pieces done, {cut} replies cut off, {llm.model_name()}")


if __name__ == "__main__":
    main(*sys.argv[1:])
