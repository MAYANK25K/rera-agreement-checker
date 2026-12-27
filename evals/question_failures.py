"""Shows which kinds of question fail with today's default (Qwen3 reranker, 8 pieces): the start of phase 6.

Run by hand: uv run python -m evals.question_failures. No model and no database: it reads the judged
answer file of phase 5. Per group it counts "whole label quote reached the model" and "judged right".
Twins ask the same thing with the same label in other words, so only the wording differs between them.
"""

import json
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
SOURCE = RESULTS / "phase-5-answers-qwen3-gpu-k8.json"
# Same label sources, checked by script: legal or plain English first, everyday words or Hinglish second.
TWINS = [("q-101", "q-102"), ("q-104", "q-103"), ("q-107", "q-108")]
# Two questions in one, read by hand in the phase 6 preparation. q-003 and q-004 ask one half each.
TWO_IN_ONE = ["q-056", "q-063", "q-064"]
ONE_HALF = ["q-003", "q-004"]


def group_table(rows):
    """Per group: questions, how many have a label, whole quote reached, judged right."""
    table = {}
    for r in rows:
        t = table.setdefault(
            r["group"], {"questions": 0, "with_label": 0, "reached": 0, "right": 0}
        )
        t["questions"] += 1
        t["with_label"] += r["quote_reached"] is not None
        t["reached"] += bool(r["quote_reached"])
        t["right"] += bool(r["verdict"]["pass"])
    return table


def short(r):
    return {"reached": r["quote_reached"], "right": r["verdict"]["pass"]}


def pair_rows(rows, pairs):
    by_id = {r["id"]: r for r in rows}
    out = []
    for first, second in pairs:
        a, b = short(by_id[first]), short(by_id[second])
        out.append(
            {"first": first, "first_reached": a["reached"], "first_right": a["right"]}
            | {"second": second, "second_reached": b["reached"], "second_right": b["right"]}
        )
    return out


def main():
    saved = json.loads(SOURCE.read_text(encoding="utf-8"))
    rows = saved["rows"]
    by_id = {r["id"]: r for r in rows}
    result = {
        "source": SOURCE.name,
        "by_group": group_table(rows),
        "twins": pair_rows(rows, TWINS),
        "two_in_one": {i: short(by_id[i]) for i in TWO_IN_ONE},
        "one_half": {i: short(by_id[i]) for i in ONE_HALF},
    }
    path = RESULTS / "phase-6-failures.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
