"""The hidden set beside the daily set for the README: right answers by group, then the other counts.

evals/phase_8_tables.py calls it. The daily answers are counted by the same code as the hidden ones
(totals in evals/hidden_run.py), so both columns mean the same. Only totals, never a hidden row.
"""

from evals.hidden_run import totals

HIDDEN_MEASURES = (
    ("confident_and_wrong", "Confident and wrong"),
    ("refused_and_should_not", "Refused, answer in the documents"),
    ("refused_and_should", "Refused, answer not in the documents"),
    ("not_sure", "Not sure"),
    ("searched_again", "Searched again"),
    ("quote_reached", "Whole label quote reached the model"),
    ("right_when_quote_reached", "Right, when the quote reached the model"),
    ("right_when_quote_not_reached", "Right, when it did not"),
)


def daily_totals(rows):
    done = {r["id"]: {"done": {"answer": r, "verdict": r["verdict"]}} for r in rows}
    return totals({"unsure_left_out": 0, "rows": done})


def shown(totals, key):
    """A plain count is shown out of the answers, because the two sets have other sizes."""
    value = totals[key]
    return f"{value}/{totals['answered']}" if isinstance(value, int) else value


def hidden_lines(hidden, daily, gap):
    if not hidden or not hidden.get("judged"):
        return ["Not run yet: the hidden set has no judged answers."]
    lines = ["| Group | Daily | Hidden |", "|---|---|---|"]
    for group, share in hidden["right_by_group"].items():
        lines.append(f"| {group} | {daily['right_by_group'].get(group, '-')} | {share} |")
    lines.append(f"| All | {daily['right']} | {hidden['right']} |")
    lines += ["", "| Count | Daily | Hidden |", "|---|---|---|"]
    for key, title in HIDDEN_MEASURES:
        lines.append(f"| {title} | {shown(daily, key)} | {shown(hidden, key)} |")
    low, high = gap["gap_range"]
    return lines + ["", f"Right answers, hidden against daily: the gap is {low} to {high} points."]
