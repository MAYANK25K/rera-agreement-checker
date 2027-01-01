"""Counts how often the second search of phase 7 sent the same line again, and what that round cost.

Run by hand: uv run python -m evals.repeated_searches. It reads phase-7-answers-search.json and writes
phase-10-repeated-searches.json. No model. Each round of app/checked.py is one search line and one new
form, so the steps of a row are: form, line, form, line, form, and perhaps a second try.
"""

from app.checked import same_line
from evals.compare_rerank import RESULTS, read_json, write_json

ANSWERS = RESULTS / "phase-7-answers-search.json"
SCORES = RESULTS / "phase-10-repeated-searches.json"


def wasted_round(row):
    """The third form and the line before it, when the second line only repeats the first one."""
    lines = row["searches"]
    if len(lines) < 2 or not same_line(lines[1], lines[:1]):
        return None
    before, line, after = row["steps"][2:5]
    return {
        "id": row["id"],
        "line": lines[1],
        "same_form": before["reply"] == after["reply"],
        "right": row["verdict"]["pass"],
        # The time of one step is not saved, so tokens stand for the cost.
        "prompt_tokens": line["prompt_tokens"] + after["prompt_tokens"],
        "answer_tokens": line["completion_tokens"] + after["completion_tokens"],
    }


def count(rows):
    wasted = [w for w in map(wasted_round, rows) if w]
    return {
        "searched_twice": sum(len(r["searches"]) > 1 for r in rows),
        "same_line_twice": len(wasted),
        "same_form_after_it": sum(w["same_form"] for w in wasted),
        "of_these_wrong": sum(not w["right"] for w in wasted),
        "wasted_prompt_tokens": sum(w["prompt_tokens"] for w in wasted),
        "wasted_answer_tokens": sum(w["answer_tokens"] for w in wasted),
        "rows": wasted,
    }


if __name__ == "__main__":
    result = {"source": ANSWERS.name} | count(read_json(ANSWERS)["rows"])
    write_json(SCORES, result)
    print({k: v for k, v in result.items() if k != "rows"})
