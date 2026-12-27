"""Writes the phase 8 part of the README: judge against labeller, weak spots, ranges, Ragas, hidden set.

evals/fill_readme.py calls it. Every number comes from a file in evals/results/ made by a phase 8
script; a file that does not exist yet is named as "not run yet", never guessed.
"""

import json
from collections import Counter

from evals.agreement import ANSWERS
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS
from evals.phase_8_hidden_table import daily_totals, hidden_lines
from evals.score_ranges import MEASURES, VERSIONS

P8_START, P8_END = "<!-- phase 8: start -->", "<!-- phase 8: end -->"
TITLES = {
    "right": "Right answers",
    "confident_and_wrong": "Confident and wrong",
    "refused_and_should_not": "Refused, answer in the documents",
    "refused_and_should": "Refused, answer not in the documents",
}


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def agreement_lines(a, causes):
    fails = len(a["judge_let_through"]) + a["both_fail"]
    low, high = a["kappa_range"]
    found = ", ".join(f"{n} {cause}" for cause, n in causes.items())
    return [
        "| | Judge: pass | Judge: fail |",
        "|---|---|---|",
        f"| Labeller: pass | {a['both_pass']} | {len(a['judge_too_strict'])} |",
        f"| Labeller: fail | {len(a['judge_let_through'])} | {a['both_fail']} |",
        "",
        (
            f"They agree on {a['agree']} answers. Cohen's kappa is {a['kappa']} (likely range {low} "
            f"to {high}). The judge let {len(a['judge_let_through'])} of the {fails} answers that the "
            f"labeller failed through. Right answers: {a['right_by_judge']} by the judge, "
            f"{a['right_by_labeller']} by the labeller. Causes of the {sum(causes.values())} "
            f"differences, read one by one: {found}."
        ),
    ]


def weak_spot_lines(w):
    if not w:
        return ["Not run yet: the judge has not marked the changed answers."]
    lines = ["| Test | Answers | Passed (changed against before) | Fail to pass | Pass to fail |"]
    lines[0] += " Changes toward the labeller | Likely range, points | Weak spot |"
    lines.append("|---|---|---|---|---|---|---|---|")
    keys = ("rows", "passed", "fail_to_pass", "pass_to_fail", "changed_toward_labeller")
    for name, s in w.items():
        if name != "broken_replies":
            low, high = (round(x * 100, 1) for x in s["gap_range"])
            cells = [s[k] for k in keys]
            cells += [f"{low} to {high}", "yes" if s["weak_spot"] else "no"]
            lines.append(f"| {name} | " + " | ".join(map(str, cells)) + " |")
    broken = w.get("broken_replies") or {}
    return lines + ["", f"Judge replies that did not parse, kept apart: {sum(broken.values())}."]


def cell(share):
    low, high = share["range"]
    return f"{share['count']} ({low} to {high})"


def range_lines(r):
    lines = ["| Version | " + " | ".join(TITLES[m] for m in MEASURES) + " |"]
    lines.append("|---|" + "---|" * len(MEASURES))
    for name in VERSIONS:
        v = r["versions"][name]
        lines.append(f"| {v['name']} | " + " | ".join(cell(v[m]) for m in MEASURES) + " |")
    lines.append("")
    for pair, c in r["compared"].items():
        old, new = (VERSIONS[n] for n in pair.split(" -> "))
        low, high = c["right_range"]
        proven = "more than luck" if c["right_proven"] else "not proven"
        lines.append(
            f"- {new} against {old}: {c['right_gap']:+d} right answers ({low} to {high} points, "
            f"{proven}), {c['confident_and_wrong_gap']:+d} confident and wrong."
        )
    j = r["judge_against_labeller"]
    lines.append(
        f"- Judge against labeller on the same 100 answers: {cell(j['judge'])} against "
        f"{cell(j['labeller'])}, gap {j['gap_range'][0]} to {j['gap_range'][1]} points."
    )
    return lines


def ragas_lines(c):
    if not c:
        return ["Not run yet: Ragas has not scored the answers."]
    lines = ["| Ragas score against our mark | Answers | Agree | Kappa | Mean Ragas, ours pass |"]
    lines[0] += " Mean Ragas, ours fail | Ragas failed |"
    lines.append("|---|---|---|---|---|---|---|")
    for name, s in c.items():
        if isinstance(s, dict) and name != "sample":
            cells = [s["rows"], s["agree"], s["kappa"], s["mean_ragas_where_ours_pass"]]
            cells += [s["mean_ragas_where_ours_fail"], s["ragas_failed"]]
            lines.append(f"| {name} | " + " | ".join(map(str, cells)) + " |")
    note = f"Ragas {c['ragas']}, judge model {c['judge_model']}, a 1.0 counts as a pass."
    if c.get("sample"):
        note += (
            f" A fixed sample of the marked answers, {c['sample']['per_group']} from each group, "
            f"seed {c['sample']['seed']}: all of them would take too long on one server slot."
        )
    return lines + ["", note]


def gate_lines(g):
    return [
        (
            f"**The score gate.** On every pull request GitHub runs `evals/gate.py` on "
            f"{g['candidate']} against {g['baseline']} (`evals/gate.json`). It fails when a prompt or "
            f"one of the {len(g['answer_path'])} files on the answer path changed since the answers "
            f"were saved, when the judge's kappa is below {g['min_kappa']} (the low end of its range "
            "above) or its prompt changed, or when the candidate is worse: fewer right or more "
            f"confident wrong answers by more than luck, more than {g['most_lost_in_a_group']} right "
            "answers lost in one group, or fewer refusals on the questions that the documents do not "
            "answer. No model runs on GitHub, so a new version must be answered and judged on the "
            "laptop first."
        )
    ]


def phase_8_numbers():
    causes = Counter(row["cause"] for row in read_rows(RESULTS / "phase-8-disagreements.csv"))
    daily, ranges = daily_totals(load(ANSWERS)["rows"]), load("phase-8-ranges.json")
    parts = [
        ["**The judge against the labeller**", ""],
        agreement_lines(load("phase-8-agreement.json"), dict(causes.most_common())),
        ["", "**Weak spots of the judge**", ""],
        weak_spot_lines(load("phase-8-judge-test-scores.json")),
        ["", "**Likely ranges** (95 in 100, by resampling the questions)", ""],
        range_lines(ranges),
        ["", "**Ragas on the same answers**", ""],
        ragas_lines(load("phase-8-ragas-compare.json")),
        ["", "**Hidden set, first use** (the phase 7 version, once)", ""],
        hidden_lines(load("phase-8-hidden.json"), daily, ranges["hidden_against_daily"]),
        [""],
        gate_lines(json.loads((RESULTS.parent / "gate.json").read_text(encoding="utf-8"))),
    ]
    return "\n".join(line for part in parts for line in part)
