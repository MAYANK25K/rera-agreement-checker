"""Writes an answer to a question from numbered texts.

evals/run.py calls it for both starting points: A gives whole documents, B gives five
found pieces. The prompt is the same for both, so only the texts differ between them.
Since phase 6 every prompt marks old and wrong rules with a NOTE line (app/replaced.py).
"""

from pathlib import Path

from app.llm import chat
from app.replaced import with_notes

PROMPT_FILE = Path(__file__).parent / "prompts" / "answer.txt"
VERSION, RULES = PROMPT_FILE.read_text(encoding="utf-8").split("\n", 1)
NOT_FOUND = "I did not find this"


def block(n, t):
    # A note from app/replaced.py stands right above the text it is about, under the head line.
    note = f"{t['note']}\n" if t.get("note") else ""
    return f"[{n}] {t['doc']}, page {t['page']}\n{note}{t['text']}"


def numbered(texts):
    """Turn pieces into "[1] act-2016, page 14" blocks that the answer can point to."""
    return "\n\n".join(block(n, t) for n, t in enumerate(texts, 1))


def messages(question, texts):
    # The texts come first and the question last. For A the long start of the prompt is then
    # the same for every question, and the server can reuse its work on it.
    # Since phase 6 an old or wrong rule carries a NOTE with today's words (app/replaced.py).
    return [
        {"role": "system", "content": f"{RULES}\nTexts:\n\n{numbered(with_notes(texts))}"},
        {"role": "user", "content": question},
    ]


def answer(question, texts):
    """Return the answer text and the token counts."""
    return chat(messages(question, texts))


def refused(text):
    return NOT_FOUND.lower() in text.lower()
