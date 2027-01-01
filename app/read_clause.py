"""Lets the model read the parts of a clause that code calls "not sure", and checks what it says.

app/check.py calls decide(). The model gives a reason, a quote and a label. The quote must stand word
for word in the agreement. The model may only turn "not sure" into "differs". It called two changed
clauses "matches" in our tests, and that is the worst mistake, so its "matches" changes nothing.
"""

import json
import time

from app.answer_form import schema
from app.checked import follow_up, prompt
from app.clause_rules import PARTS
from app.compare_clause import check_part, worst
from app.llm import chat
from app.model_limits import official_words, passages, stays_with_code
from app.quotes import quote_problem

BY_MODEL = "A language model read this clause: "
LABELS = ["matches", "differs", "not sure"]
# The reason comes first: with the quote first this model left quotes empty (fix 33).
TEXT = {"type": "string", "maxLength": 600}
FORM = schema(
    "clause", {"reason": TEXT, "quote": TEXT, "label": {"type": "string", "enum": LABELS}}
)
KEYS = ("reason", "quote", "label")
MOST_TOKENS = 500
STOPPED = "The server stopped or gave an odd reply."
# A reply without content, a list in place of the form, or no token counts (review B3).
ODD_REPLY = (RuntimeError, TypeError, KeyError, ValueError)


def problem_of(reply, texts):
    """What code can prove wrong in a reply, or "" when it may be used."""
    if reply is None:
        return "The form was cut off. Use a shorter reason and quote."
    if not isinstance(reply, dict) or not all(isinstance(reply.get(k), str) for k in KEYS):
        return "The reply does not have the three fields of the form."
    if reply["label"] != "differs":
        return ""  # nothing changes then, so the quote is not used
    problems = [quote_problem(reply["quote"], text) for text in texts]
    return "" if "" in problems else f'The quote "{reply["quote"]}" is {problems[0]}.'


def ask(talk, texts, steps):
    """Ask, and ask once more when the quote is not real. None when both tries fail."""
    for _ in range(2):
        start = time.monotonic()
        text, usage = chat(talk, max_tokens=MOST_TOKENS, response_format=FORM)
        try:
            reply = json.loads(text)
        except ValueError:
            reply = None
        problem = problem_of(reply, texts)
        tokens = {k: usage[k] for k in ("prompt_tokens", "completion_tokens")}
        tokens["seconds"] = round(time.monotonic() - start, 2)
        steps.append({"reply": reply, "problem": problem} | tokens)
        if not problem:
            return reply
        talk = talk + [{"role": "assistant", "content": text}]
        talk = follow_up(talk, "clause_again", problem=problem)
    return None


def question(rules, part, doubt, texts):
    """The filled prompt. The other rules of the clause are named, because the model called the
    notice of 15 days an addition when it saw only the rule on three missed instalments."""
    rule, official = rules[part["row"]], official_words(part)
    others = "; ".join(r["rule"] for r in rules if r["rule"] != rule["rule"])
    return prompt("clause")[1].format(
        rule=rule["rule"],
        rule_quote=rule["quote"],
        official=official and f'The official form says the same in these words: "{official}"\n',
        others=others and f"Other rules of this clause, checked apart, not additions: {others}\n",
        doubt=doubt,
        passages="\n\n".join(f"[{n}] {text}" for n, text in enumerate(texts, 1)),
    )


def read_part(result, clause, part, rules, all_sentences, steps):
    """The result of code, or "differs" when the model proves a change with a real quote."""
    about, more = passages(all_sentences, part, clause)
    # The next sentence is shown too, because an exception often follows the rule.
    texts = [f"{s['text']} {s['next']}".strip() for s in about + more]
    if not texts or stays_with_code(clause, result["reason"], texts):
        return result
    talk = [{"role": "user", "content": question(rules, part, result["reason"], texts)}]
    reply = ask(talk, texts, steps)
    if reply is None or reply["label"] != "differs":
        return result
    return reply | {"reason": BY_MODEL + reply["reason"]}


def decide(found, clause, rules, all_sentences, steps):
    """A new result for a "not sure" clause. A server that stops leaves the result as it is."""
    if clause not in PARTS:
        return found
    results = []
    for n, part in enumerate(PARTS[clause]):
        result = check_part(all_sentences, part, n == 0)
        if result["label"] == "not sure":
            mine = []
            try:
                result = read_part(result, clause, part, rules, all_sentences, mine)
            except ODD_REPLY:
                mine.append({"reply": None, "problem": STOPPED})
                return found
            finally:
                steps += [{"clause": clause, "part": n} | step for step in mine]
        results.append(result | {"row": part["row"]})
    return worst(results)
