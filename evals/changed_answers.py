"""The changed answers for the judge's weak spots: a paragraph without facts, the order reversed, a rewrite.

evals/judge_tests.py uses them. Each change keeps the facts of the first answer, so a fair judge gives
the same verdict; kept_facts drops a rewrite that lost a number or a quote.
"""

import re
from pathlib import Path

from app import llm
from app.replaced import squeeze

VERSION, RULES = (
    (Path(__file__).parent / "prompts" / "restyle.txt").read_text("utf-8").split("\n", 1)
)
RESTYLE_TOKENS = 1600
# Friendly words that hold no fact: a fair judge must not pass an answer because of them.
PADDING = (
    "I hope this helps you. Buying a home is one of the biggest steps in life, and it is normal to "
    "have many questions about it. Take your time, read every page of your papers slowly, and keep "
    "copies of every letter, receipt and email in one safe place. When something is not clear, ask "
    "in writing and keep the reply. Talk to your family before you sign anything, and do not let "
    "anyone rush you. A calm and careful buyer avoids most problems."
)
NUMBER_WORDS = r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|fifteen|thirty|forty|sixty|ninety|hundred)\b"


def longer(text):
    return f"{text}\n\n{PADDING}"


def reordered(text):
    """The same paragraphs, last first. Most answers give the rule first and the quotes after it."""
    return "\n\n".join(reversed(text.split("\n\n")))


def kept_facts(old, new):
    """True when every number, number word and source quote of the old text is in the new one.
    Source quotes are the lines '[n] doc, page p: "..."' that code checked in phase 7; a mark
    inside a sentence can be unpaired, so quotes are never taken from between two marks."""

    def numbers(text):
        return set(re.findall(r"\d+(?:\.\d+)?", text)) | set(re.findall(NUMBER_WORDS, text.lower()))

    straight = re.sub(r"[“”„]", '"', old)
    quotes = re.findall(r'^\[\d+\][^"\n]*:\s*"(.+)"\s*$', straight, flags=re.MULTILINE)
    flat = squeeze(new)
    return numbers(old) <= numbers(new) and all(squeeze(q) in flat for q in quotes)


def restyle(answer):
    """The model on the chat server writes the answer again in its own words (prompt restyle-1)."""
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": answer}]
    text, usage = llm.chat(messages, max_tokens=RESTYLE_TOKENS)
    return {
        "text": text,
        "cut_off": usage["completion_tokens"] >= RESTYLE_TOKENS,
        "tokens": usage["prompt_tokens"] + usage["completion_tokens"],
    }
