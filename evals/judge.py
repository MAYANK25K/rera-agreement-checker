"""Marks each saved answer as pass or fail against the needed facts of its label.

Run by hand: uv run python -m evals.judge evals/results/phase-2-a.json [QUESTIONS]. The chat server must
run the judge model, which comes from another maker than the model that wrote the answers.
It writes the verdicts into the same file. Phase 8 checks how far we can trust this judge.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from app import llm
from evals.check_labels import read_rows

EVALS = Path(__file__).parent
VERSION, RULES = (EVALS.parent / "app" / "prompts" / "judge.txt").read_text("utf-8").split("\n", 1)
# In these groups "not found" can be the right answer, so the judge reads it.
REFUSAL_CAN_BE_RIGHT = ("not in the documents", "trick")
# The reason comes before the verdict, so the model thinks before it decides.
FORM = {
    "type": "json_schema",
    "json_schema": {
        "name": "verdict",
        "schema": {
            "type": "object",
            "properties": {"reason": {"type": "string"}, "pass": {"type": "boolean"}},
            "required": ["reason", "pass"],
        },
    },
}


def ask(question, facts, answer):
    text = f"Question: {question}\n\nNeeded facts: {facts}\n\nAnswer:\n{answer}"
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": text}]
    reply, _ = llm.chat(messages, max_tokens=300, response_format=FORM)
    return json.loads(reply)


def verdict(row, facts):
    """A refusal is decided by code, because the judge passed 22 wrong ones."""
    if row["refused"] and row["group"] not in REFUSAL_CAN_BE_RIGHT:
        return {"reason": "Code: refused, but the documents have the answer.", "pass": False}
    return ask(row["question"], facts, row["answer"])


def by_group(rows):
    """Right answers per group, as "passed/total", so one average cannot hide a weak group."""
    total, passed = Counter(r["group"] for r in rows), Counter()
    passed.update(r["group"] for r in rows if r["verdict"]["pass"])
    return {group: f"{passed[group]}/{n}" for group, n in total.items()}


def main(path, questions="questions.csv"):
    result = json.loads(path.read_text(encoding="utf-8"))
    judge = llm.model_name()
    if judge == result["model"]:
        raise SystemExit(f"{judge} wrote the answers, so it must not judge them.")
    facts = {row["id"]: row["facts"] for row in read_rows(EVALS / questions)}
    for row in result["rows"]:
        row["verdict"] = verdict(row, facts[row["id"]])
        print(row["id"], row["verdict"]["pass"], flush=True)
    passed = sum(row["verdict"]["pass"] for row in result["rows"])
    result["judge"] = {"model": judge, "prompt": VERSION}
    result["totals"] |= {
        "right": f"{passed}/{len(result['rows'])}",
        "right_by_group": by_group(result["rows"]),
    }
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
