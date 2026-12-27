"""Lets the model decide by itself how often to search: the agent loop of phase 10, an experiment.

evals/run_agent.py calls it. After each search the model keeps the clauses that help and writes a
line for the part that is missing, or none. Code sets the limits: at most four searches, no line
twice, and never more clauses than the first search gave. app/checked.py then writes the answer.
"""

from pathlib import Path

from app.answer import messages
from app.answer_form import schema
from app.checked import ask, checked_answer, mix, same_line

# The prompt moves to app/prompts only if the loop wins.
PLAN = Path(__file__).parent / "prompts" / "plan.txt"
VERSION, RULES = PLAN.read_text(encoding="utf-8").split("\n", 1)
MOST_SEARCHES = 4
# With at most five kept, a new search always finds room among the eight clauses.
MOST_KEPT = 5


def plan_form(clause_count):
    number = {"type": "integer", "minimum": 1, "maximum": clause_count}
    fields = {
        "missing": {"type": "string", "maxLength": 200},
        "keep": {"type": "array", "maxItems": MOST_KEPT, "items": number},
        "search": {"type": "string", "maxLength": 200},
    }
    return schema("plan", fields)


def collect(question, search):
    """The clauses of all searches, the kept ones first, the search lines, and every step."""
    clauses, tried, steps = search(question), [question], []
    room = len(clauses)
    while clauses and len(tried) < MOST_SEARCHES:
        talk = messages(question, clauses, RULES)
        plan = ask(talk, plan_form(len(clauses)), steps)[1]
        # A cut-off plan leaves the clauses as they are. The step is saved with the reply None.
        if plan is None:
            break
        kept = [clauses[n - 1] for n in dict.fromkeys(plan["keep"]) if 1 <= n <= len(clauses)]
        line = plan["search"].strip()
        again = not line or same_line(line, tried)
        others = [clauses] if again else [search(line), clauses]
        # Kept clauses stay in front. New and old ones take turns for the places that are left.
        clauses = mix([kept + mix(others, 2 * room)], room)
        if again:
            break
        tried.append(line)
    return clauses, tried[1:], steps


def agent_answer(question, search):
    """The same result as checked_answer, so both ways can be saved and judged alike."""
    clauses, searches, steps = collect(question, search)
    # No search inside the answer step: only the way of searching may differ between the two.
    result = checked_answer(question, clauses, None)
    return result | {"searches": searches, "steps": steps + result["steps"]}
