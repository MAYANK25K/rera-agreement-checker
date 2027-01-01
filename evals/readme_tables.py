"""Writes the two short score tables of the README: before against now, and the hidden questions.

evals/fill_readme.py calls it. Every number is read from evals/results/. The hidden column takes the
second run (phase-12-hidden.json) as soon as that file holds judged answers, and the first one
(phase-8-hidden.json) until then. The long tables of each phase are in docs/scores.md.
"""

from evals.demo_questions import ANSWERS as NOW
from evals.gate import right
from evals.phase_9_tables import load
from evals.phase_11_runs import FRESH
from evals.score_ranges import flags_from_count, share_range, unpaired_gap

TOP_START, TOP_END = "<!-- before and now: start -->", "<!-- before and now: end -->"
STARTS = ("phase-2-a.json", "phase-2-b.json")
# The app was changed a little after the first hidden run, so each run names the daily file it fits.
HIDDEN_RUNS = (
    ("phase-12-hidden.json", "second and last use", NOW),
    ("phase-8-hidden.json", "first use", "phase-7-answers-search.json"),
)
MEASURES = {
    "right": "Right answers",
    "confident_and_wrong": "Confident and wrong",
    "refused_and_should_not": "Refused, although the documents have the answer",
    "refused_and_should": "Refused, when the documents do not have the answer",
}


def newest_hidden(read=load):
    """The newest hidden totals that the judge has marked, when they were made, and their daily file."""
    for name, use, daily in HIDDEN_RUNS:
        totals = read(name)
        if totals and totals.get("judged"):
            return totals, use, daily
    raise FileNotFoundError("no judged hidden totals")


def hidden_cell(hidden, key):
    value = hidden[key]
    return f"{value}/{hidden['judged']}" if isinstance(value, int) else value


def spread(scores):
    low, high = scores["range"]
    return f"{low} to {high}"


def question_rows(ranges, hidden, use):
    versions = [ranges["versions"][name] for name in (*STARTS, NOW)]
    lines = [
        f"| Questions | Start: no search | Start: simple search | Now | Hidden questions, {use} |",
        "|---|---|---|---|---|",
    ]
    for key, title in MEASURES.items():
        cells = [version[key]["count"] for version in versions] + [hidden_cell(hidden, key)]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
        if key == "right":
            spreads = [version[key] for version in versions]
            spreads.append(share_range(flags_from_count(hidden[key])))
            lines.append("| Likely range, in 100 | " + " | ".join(map(spread, spreads)) + " |")
    return lines


def hidden_line(hidden, daily_name):
    rows = load(daily_name)["rows"]
    daily = [int(right(row)) for row in rows]
    low, high = unpaired_gap(flags_from_count(hidden["right"]), daily)
    return (
        f"The version that answered the hidden questions has {sum(daily)}/{len(daily)} on the daily "
        f"ones. Hidden against daily: {low * 100:.1f} to {high * 100:.1f} points. When search found the "
        f"whole rule, {hidden['right_when_quote_reached']} hidden answers are right, and "
        f"{hidden['right_when_quote_not_reached']} when it did not."
    )


def agreement_rows():
    code, model = load("phase-9-code-only.json"), load("phase-9-with-model.json")
    lines = ["| Agreement check | Code alone | Code and model (now) |", "|---|---|---|"]
    for key, title in (
        ("made", "Right, agreements that we changed ourselves"),
        ("public", "Right, public blank agreements"),
    ):
        lines.append(
            f"| {title} | {code[key]['totals']['right']} | {model[key]['with_model']['right']} |"
        )
    worst = [
        sum(code[key]["totals"]["worst_mistakes"] for key in ("made", "public")),
        sum(model[key]["with_model"]["worst_mistakes"] for key in ("made", "public")),
    ]
    lines.append(f'| Changed clauses called "matches" in these files | {worst[0]} | {worst[1]} |')
    return lines


def attack_line():
    attacks = load(f"{FRESH}.json")["attacks"].values()
    fresh = load("phase-9-review.json")["fresh"]
    return (
        f"**New tricks still get through.** A separate reviewer (a language model that had read the "
        f"code) wrote {len(attacks)} new attack files, and "
        f'{sum(not row["ok"] for row in attacks)} ended in a wrong "matches". Of {fresh["changed"]} '
        f'clauses changed in new words, {fresh["wrong_matches"]} were called "matches".'
    )


def top_numbers():
    hidden, use, daily = newest_hidden()
    lines = question_rows(load("phase-8-ranges.json"), hidden, use)
    lines += ["", hidden_line(hidden, daily), "", *agreement_rows(), "", attack_line()]
    return "\n".join(lines)
