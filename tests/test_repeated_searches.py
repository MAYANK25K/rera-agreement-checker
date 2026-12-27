"""Tests for the count of repeated search lines, on small made-up rows of an answer file.

pytest runs it. No server and no saved result is needed.
"""

from evals.repeated_searches import count


def step(reply):
    return {"reply": reply, "prompt_tokens": 100, "completion_tokens": 10}


def row(lines, last="a"):
    forms = [step({"answer": "a"}), step({"search": lines[0]}), step({"answer": "a"})]
    if len(lines) > 1:
        forms += [step({"search": lines[1]}), step({"answer": last})]
    return {"id": "q", "searches": lines, "steps": forms, "verdict": {"pass": False}}


def test_only_a_repeated_line_counts_as_wasted():
    rows = [row(["fee"]), row(["fee", "refund"]), row(["fee", "Fee."]), row(["fee", "fee"], "b")]
    result = count(rows)
    assert (result["searched_twice"], result["same_line_twice"]) == (3, 2)
    assert result["same_form_after_it"] == 1
    assert result["wasted_prompt_tokens"] == 400
