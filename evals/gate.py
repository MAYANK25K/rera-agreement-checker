"""The score gate: GitHub stops a pull request whose saved answers are stale or worse than before.

The check runs uv run python -m evals.gate on every pull request; no model is needed. evals/gate.json
names the baseline and the candidate answer file (both judged), the agreement file of the judge and
the fingerprint of the files on the answer path. After a new run: python -m evals.gate fingerprint.
"""

import hashlib
import json
import sys
from pathlib import Path

from app.checked import prompt
from evals import judge
from evals.compare_rerank import RESULTS, read_json
from evals.metrics import bootstrap_gap

ROOT = RESULTS.parent.parent
GATE = RESULTS.parent / "gate.json"
OUTSIDE = "not in the documents"
PROMPTS = ("answer", "proof", "quote_again", "search_again")  # the order run_f saves them in


def flags(rows, test):
    """1 or 0 per answer, sorted by id, so place n is the same question in two files."""
    return [int(test(r)) for r in sorted(rows, key=lambda r: r["id"])]


def right(row):
    return bool(row["verdict"]["pass"])


def sure_and_wrong(row):
    return not row["verdict"]["pass"] and not row["refused"]


def compare(base, cand, most_lost):
    """Not worse than the baseline: right answers and confident wrong ones by more than luck, each
    group by its count, and never fewer refusals where the documents have no answer."""
    if sorted(r["id"] for r in base) != sorted(r["id"] for r in cand):
        return ["the candidate and the baseline answer other questions"]
    problems = []
    if bootstrap_gap(flags(cand, right), flags(base, right))[1] < 0:
        problems.append("fewer right answers than the baseline, more than luck")
    if bootstrap_gap(flags(cand, sure_and_wrong), flags(base, sure_and_wrong))[0] > 0:
        problems.append("more confident wrong answers than the baseline, more than luck")
    for group in dict.fromkeys(r["group"] for r in base):
        lost = sum(right(r) for r in base if r["group"] == group)
        lost -= sum(right(r) for r in cand if r["group"] == group)
        if lost > most_lost:
            problems.append(f"{group}: {lost} right answers lost (at most {most_lost})")
    refused = [sum(r["refused"] for r in rows if r["group"] == OUTSIDE) for rows in (base, cand)]
    if refused[1] < refused[0]:
        problems.append(f"refused {refused[1]} questions {OUTSIDE}, the baseline {refused[0]}")
    return problems


def fingerprint(files, root=ROOT):
    """A short hash per file. Line ends are made the same, so Windows and GitHub agree."""
    data = {f: (Path(root) / f).read_bytes().replace(b"\r\n", b"\n") for f in files}
    return {f: hashlib.sha256(text).hexdigest()[:16] for f, text in data.items()}


def stale_files(saved, root=ROOT):
    now = fingerprint(list(saved), root)
    return [f"{f} changed since the answers were saved" for f in saved if now[f] != saved[f]]


def current_prompts():
    return {"prompts": [prompt(name)[0] for name in PROMPTS], "judge": judge.VERSION}


def stale_prompts(saved, now):
    # Files before phase 7 saved one prompt as a plain word, later ones a list.
    used = saved["prompt"] if isinstance(saved["prompt"], list) else [saved["prompt"]]
    found = []
    if used != now["prompts"]:
        found.append(f"prompts {', '.join(now['prompts'])} now, the answers used {', '.join(used)}")
    if saved["judge"]["prompt"] != now["judge"]:
        found.append(
            f"judge prompt {now['judge']} now, the verdicts used {saved['judge']['prompt']}"
        )
    return found


def judge_problems(agreement, min_kappa, judge_prompt):
    """The judge is trusted only as far as it agreed with the labeller, with the same prompt."""
    found = []
    if agreement["judge_prompt"] != judge_prompt:
        found.append("the judge prompt changed since its agreement with the labeller was measured")
    if agreement["kappa"] < min_kappa:
        found.append(f"judge kappa {agreement['kappa']} is below {min_kappa}")
    return found


def problems(config):
    base, cand = (read_json(RESULTS / config[key]) for key in ("baseline", "candidate"))
    found = stale_prompts(cand, current_prompts()) + stale_files(config["answer_path"])
    agreement = read_json(RESULTS / config["agreement"])
    found += judge_problems(agreement, config["min_kappa"], judge.VERSION)
    return found + compare(base["rows"], cand["rows"], config["most_lost_in_a_group"])


def main(*args):
    config = read_json(GATE)
    if args == ("fingerprint",):
        print(json.dumps(fingerprint(list(config["answer_path"])), indent=1))
        return
    found = problems(config)
    print("\n".join(found) or "the score gate passed")
    raise SystemExit(1 if found else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
