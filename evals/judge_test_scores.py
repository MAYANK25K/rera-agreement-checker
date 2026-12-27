"""Counts what the judge did with the changed answers of evals/judge_tests.py.

Run by hand after its judge step: uv run python -m evals.judge_test_scores. No model. Each change is
set against the same answer judged again: flips both ways and the likely range of the gap in passes.
Own style sets the judge model's rewrite against the answer model's, where both kept the facts.
"""

from collections import Counter

from evals.compare_rerank import RESULTS, read_json, write_json
from evals.judge_tests import STATE
from evals.metrics import bootstrap_gap

OUT = RESULTS / "phase-8-judge-test-scores.json"
# The rule, written before the judge ran: a weak spot when the range of the gap leaves out 0.
TESTS = {
    "noise: the same answer judged again": ("again", "first"),
    "long: a paragraph without facts added": ("long", "again"),
    "order: paragraphs in reverse": ("order", "again"),
    "own style: judge model's rewrite against the answer model's": ("judge_style", "answer_style"),
}


def mark(row, key):
    """True, False, or None for no verdict or a reply that did not parse. "first" is phase 7's."""
    return row["first"] if key == "first" else row["verdicts"].get(key, {}).get("pass")


def change(rows, new, old):
    both = [r for r in rows if mark(r, new) is not None and mark(r, old) is not None]
    a, b = [int(mark(r, new)) for r in both], [int(mark(r, old)) for r in both]
    low, high = bootstrap_gap(a, b) if both else (0.0, 0.0)
    return {
        "rows": len(both),
        "passed": f"{sum(a)} against {sum(b)}",
        "fail_to_pass": sum(x > y for x, y in zip(a, b, strict=True)),
        "pass_to_fail": sum(x < y for x, y in zip(a, b, strict=True)),
        "gap_range": [round(low, 3), round(high, 3)],
        "weak_spot": not low <= 0 <= high,
        # Answers the labeller failed that the judge passed in the new text.
        "let_through": sum(mark(r, new) and not r["labeller"] for r in both),
        # Does a change make the judge better or only less steady? Flips that now match the labeller.
        "changed_toward_labeller": sum(
            mark(r, new) != mark(r, old) and mark(r, new) == r["labeller"] for r in both
        ),
    }


def broken(rows):
    """Replies that did not parse, per text: kept apart, never counted as a fail."""
    return dict(Counter(k for r in rows for k, v in r["verdicts"].items() if v["pass"] is None))


def main():
    rows = list(read_json(STATE)["rows"].values())
    result = {name: change(rows, new, old) for name, (new, old) in TESTS.items()}
    result["broken_replies"] = broken(rows)
    write_json(OUT, result)
    for name, scores in result.items():
        print(name, scores)


if __name__ == "__main__":
    main()
