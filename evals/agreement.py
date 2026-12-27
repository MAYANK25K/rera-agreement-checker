"""How far the judge agrees with a labeller who marked the same 100 answers without seeing it.

Run by hand: uv run python -m evals.agreement. No model. It reads the labeller's marks in
evals/answer_marks.csv and the judge's verdicts in the final answers of phase 7, and writes
evals/results/phase-8-agreement.json: the four kinds of pairs, agreement, Cohen's kappa, by group.
"""

import csv

from evals.compare_rerank import RESULTS, read_json, write_json
from evals.metrics import likely_range

ANSWERS = "phase-7-answers-search.json"
MARKS = RESULTS.parent / "answer_marks.csv"


def cohen_kappa(a, b):
    """Agreement of two markers beyond chance: (seen - chance) / (1 - chance).

    a and b hold True (pass) or False (fail) for the same answers in the same order. Chance is the
    agreement two markers reach when each keeps its own pass rate but marks at random.
    """
    if len(a) != len(b) or not a:
        raise ValueError("both markers need the same answers")
    n = len(a)
    seen = sum(x == y for x, y in zip(a, b, strict=True)) / n
    pass_a, pass_b = sum(a) / n, sum(b) / n
    chance = pass_a * pass_b + (1 - pass_a) * (1 - pass_b)
    if chance == 1:
        raise ValueError("kappa needs two kinds of marks; here everything has the same mark")
    return (seen - chance) / (1 - chance)


def table(ids, labeller, judge):
    """The four kinds of pairs. The two kinds of disagreement are named, so they can be read."""
    pairs = list(zip(ids, labeller, judge, strict=True))
    return {
        "both_pass": sum(lab and jud for _, lab, jud in pairs),
        "both_fail": sum(not lab and not jud for _, lab, jud in pairs),
        "judge_too_strict": [i for i, lab, jud in pairs if lab and not jud],
        "judge_let_through": [i for i, lab, jud in pairs if jud and not lab],
    }


def joined(marks, saved):
    """One row per marked answer; "unsure" marks are left out. Code, not the model, fails a refusal
    of a question that the documents answer, so those rows are flagged."""
    verdicts = {r["id"]: r for r in saved["rows"]}
    return [
        {
            "id": m["id"],
            "group": verdicts[m["id"]]["group"],
            "labeller": m["mark"] == "pass",
            "judge": verdicts[m["id"]]["verdict"]["pass"],
            "by_code": verdicts[m["id"]]["verdict"]["reason"].startswith("Code:"),
        }
        for m in marks
        if m["mark"] != "unsure"
    ]


def agree(rows):
    return f"{sum(r['labeller'] == r['judge'] for r in rows)}/{len(rows)}"


def kappa(rows):
    return cohen_kappa([r["labeller"] for r in rows], [r["judge"] for r in rows])


def scores(rows):
    model = [r for r in rows if not r["by_code"]]
    groups = dict.fromkeys(r["group"] for r in rows)
    return {
        "marked": len(rows),
        "right_by_labeller": f"{sum(r['labeller'] for r in rows)}/{len(rows)}",
        "right_by_judge": f"{sum(r['judge'] for r in rows)}/{len(rows)}",
        "agree": agree(rows),
        "kappa": round(kappa(rows), 3),
        "kappa_range": [round(k, 3) for k in likely_range(rows, kappa)],
        "decided_by_code": agree([r for r in rows if r["by_code"]]),
        "decided_by_model": {"agree": agree(model), "kappa": round(kappa(model), 3)},
        "agree_by_group": {g: agree([r for r in rows if r["group"] == g]) for g in groups},
    } | table(*([r[k] for r in rows] for k in ("id", "labeller", "judge")))


def main():
    with MARKS.open(encoding="utf-8", newline="") as file:
        marks = list(csv.DictReader(file))
    saved = read_json(RESULTS / ANSWERS)
    result = {
        "answers": ANSWERS,
        "marks": MARKS.name,
        # The gate trusts this agreement only while the judge keeps this prompt.
        "judge_model": saved["judge"]["model"],
        "judge_prompt": saved["judge"]["prompt"],
        "unsure_left_out": sum(m["mark"] == "unsure" for m in marks),
    } | scores(joined(marks, saved))
    write_json(RESULTS / "phase-8-agreement.json", result)
    print(result)


if __name__ == "__main__":
    main()
