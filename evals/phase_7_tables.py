"""Writes the phase 7 part of the README: the measures of each answer file and the two decisions.

evals/fill_readme.py calls it. The measures come from evals/results/phase-7-scores.json (made by
evals/trust_scores.py), the luck ranges from the judged answer files. The two rules were written
in the notes before the judge ran, and this file only applies them.
"""

import json
from pathlib import Path

from evals.metrics import bootstrap_gap
from evals.phase_2_tables import luck_line

RESULTS = Path(__file__).parent / "results"
P7_START, P7_END = "<!-- phase 7: start -->", "<!-- phase 7: end -->"
BASE = "phase-5-answers-qwen3-gpu-k8.json"
FILES = {
    BASE: "Phase 5 default",
    "phase-7-answers-form.json": "Answer inside the form",
    "phase-7-answers-form-swap.json": "Same, new words for old",
    "phase-7-answers-proof.json": "Free answer, then proof",
    "phase-7-answers-search.json": "Proof and second search",
}
MEASURES = {
    "right": "Right answers (judge)",
    "confident_and_wrong": "Confident and wrong",
    "quotes_support_the_answer": "Quotes support the answer (judge)",
    "answers_with_a_statement_without_a_quote": "Answers with a statement without a quote",
    "statements_without_a_quote": "Statements without a quote",
    "answers_with_a_quote_in_no_clause": "Answers with a quote in no clause",
    "refused_and_should": "Refused, answer not in the documents",
    "refused_and_should_not": "Refused, answer in the documents",
    "not_sure": "Of those refusals: not sure",
    "searched_again": "Searched again",
}
MOST_REFUSED = 10


def count(text):
    return int(str(text).split("/")[0])


def measures_table(scores, names=FILES):
    """One column per file that trust_scores has measured, in the order of `names`."""
    shown = [n for n in names if n in scores]
    lines = ["| Measure | " + " | ".join(names[n] for n in shown) + " |"]
    lines.append("|---|" + "---|" * len(shown))
    for key, title in MEASURES.items():
        cells = [str(scores[n].get(key, "-")) for n in shown]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    missing = [names[n] for n in names if n not in scores]
    if missing:
        lines += ["", "These files are not marked by the judge yet: " + ", ".join(missing)]
    return lines


def includes_zero(old_rows, new_rows):
    right = [
        [int(r["verdict"]["pass"]) for r in sorted(rs, key=lambda r: r["id"])]
        for rs in (new_rows, old_rows)
    ]
    low, high = bootstrap_gap(*right)
    return low <= 0 <= high


def proof_rule(old, new, old_rows, new_rows):
    """Keep the proof if it has fewer confident wrong answers than phase 5, does not lose right
    answers by more than luck, and refuses at most 10 of the 100 questions that have an answer."""
    parts = [
        new["confident_and_wrong"] < old["confident_and_wrong"],
        includes_zero(old_rows, new_rows),
        count(new["refused_and_should_not"]) <= MOST_REFUSED,
    ]
    return (
        f"- Rule set before the judge: keep the proof if confident and wrong is below "
        f"{old['confident_and_wrong']}, the likely range against phase 5 includes 0, and at most "
        f"{MOST_REFUSED} of 100 answerable questions are refused. Result: {new['confident_and_wrong']}, "
        f"{'includes 0' if parts[1] else 'does not include 0'}, {count(new['refused_and_should_not'])}, "
        + ("so kept." if all(parts) else "so removed.")
    )


def search_rule(proof, search):
    """Keep the second search only if it has more right answers and not more confident wrong ones."""
    keep = count(search["right"]) > count(proof["right"])
    keep = keep and search["confident_and_wrong"] <= proof["confident_and_wrong"]
    return (
        f"- Rule set before the judge: keep the second search if it has more right answers than the "
        f"proof alone and not more confident wrong ones. Result: {count(search['right'])} against "
        f"{count(proof['right'])} right, {search['confident_and_wrong']} against "
        f"{proof['confident_and_wrong']} confident and wrong, "
        + ("so kept." if keep else "so removed.")
    )


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def phase_7_numbers():
    scores = load("phase-7-scores.json").get("files", {})
    lines = measures_table(scores)
    base, proof, search = BASE, "phase-7-answers-proof.json", "phase-7-answers-search.json"
    if not all(n in scores for n in (base, proof, search)):
        return "\n".join(lines)
    rows = {n: load(n)["rows"] for n in (base, proof, search)}
    lines.append("")
    for new, old in ((proof, base), (search, proof), (search, base)):
        lines.append("- " + luck_line(FILES[new], FILES[old], rows[new], rows[old]))
    lines.append(proof_rule(scores[base], scores[proof], rows[base], rows[proof]))
    lines.append(search_rule(scores[proof], scores[search]))
    return "\n".join(lines)
