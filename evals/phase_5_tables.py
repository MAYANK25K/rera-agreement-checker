"""Writes the phase 5 tables for the README: the failure, the two rerankers, luck checks, and the answers.

evals/fill_readme.py calls it. Every number comes from evals/results/phase-5-failures.json,
phase-5-scores.json and the answer files, so nobody types one by hand. The answer table waits until
the judge has marked every answer file.
"""

import json
from pathlib import Path

from evals.phase_2_tables import luck_line

RESULTS = Path(__file__).parent / "results"
P5_START, P5_END = "<!-- phase 5: start -->", "<!-- phase 5: end -->"
ORDERS = {
    "search": "Search order (no reranker)",
    "bge-gpu": "bge-reranker-v2-m3",
    "qwen3-gpu": "Qwen3-Reranker-0.6B",
}
KS = ("1", "2", "3", "5", "8")
ANSWERS = {
    "phase-4-c-no-limit.json": "C, no limit, 1,500 tokens",
    "phase-5-answers-qwen3-gpu-k5.json": "Qwen3, top 5",
    "phase-5-answers-qwen3-gpu-k3.json": "Qwen3, top 3",
    "phase-5-answers-qwen3-gpu-k8.json": "Qwen3, top 8",
    "phase-5-answers-qwen3-gpu-k5r.json": "Qwen3, top 5, best last",
}
# (new, old): the answer comparisons that matter.
ANSWER_PAIRS = [(1, 0), (2, 0), (3, 0), (4, 1), (2, 1), (3, 1)]


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def word(low, high):
    return "not proven" if low <= 0 <= high else "more than luck"


def failure_line(failures):
    c, whole = failures["counts"], failures["whole_quote"]
    return (
        f"Of {failures['questions_with_a_source']} questions with a source, a right piece is in the first 5 pieces for "
        f"{c['in the top 5']}, in places 6 to 50 for {c['in the pool, not in the top 5']}, and not in the 50 for "
        f"{c['not in the pool']}. The whole label quote is in the first 5 pieces for {whole['top_5']} and in the 50 for {whole['pool']}."
    )


def retrieval_table(scores):
    head = [
        "| Order | MRR | nDCG at 5 | Right piece in top 5 | "
        + " | ".join(f"Quote whole, {k}" for k in KS)
        + " | Median tokens, 5 | Median seconds |"
    ]
    lines = head + ["|---|---|---|---|" + "---|" * (len(KS) + 2)]
    for key, title in ORDERS.items():
        s = scores[key]
        seconds = s["seconds"]["median"] if "seconds" in s else "-"
        cells = [f"{s['mrr']:.3f}", f"{s['ndcg5']:.3f}", f"{s['hit5']}/{s['questions']}"]
        cells += [str(s["reached"][k]) for k in KS] + [f"{s['median_tokens']['5']:g}", str(seconds)]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return lines


def gap_text(name, gap):
    low, high = gap["mrr_gap"]
    parts = [f"MRR {low:+.3f} to {high:+.3f} ({word(low, high)})"]
    for k in ("3", "5", "8"):
        lo, hi = gap["reached_gap"][k]
        parts.append(
            f"whole quote with {k} pieces {lo * 100:+.1f} to {hi * 100:+.1f} points ({word(lo, hi)})"
        )
    return f"- {name}: " + "; ".join(parts) + "."


def luck_lines(scores):
    lines = [
        gap_text(f"{ORDERS[k]} against the search order", scores[k])
        for k in ("bge-gpu", "qwen3-gpu")
    ]
    return lines + [gap_text("Qwen3 against bge", scores["qwen3-gpu_against_bge-gpu"])]


def answer_tables(files):
    names = list(ANSWERS.values())
    lines = ["| Score | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    keys = [
        ("right", "Right answers"),
        ("refused_outside_documents", "Refused, answer not in the documents"),
        ("refused_inside_documents", "Refused, answer in the documents"),
        ("quote_reached", "Whole quote in the text sent"),
        ("mean_prompt_tokens", "Mean prompt tokens"),
    ]
    for key, title in keys:
        lines.append(f"| {title} | " + " | ".join(str(f["totals"][key]) for f in files) + " |")
    lines += ["", "| Group | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for group in files[0]["totals"]["right_by_group"]:
        lines.append(
            f"| {group} | " + " | ".join(f["totals"]["right_by_group"][group] for f in files) + " |"
        )
    return lines


def answer_numbers():
    files = [load(name) for name in ANSWERS if (RESULTS / name).exists()]
    if len(files) < len(ANSWERS) or not all("right" in f["totals"] for f in files):
        return [
            "The answer files are not all marked by the judge yet, so there is no table of right answers."
        ]
    lines = answer_tables(files) + [""]
    # The open test of phase 4: the same C, the same questions, with and without the limit.
    with_limit = load("phase-4-c.json")["rows"]
    lines.append(
        "- " + luck_line("C without the limit", "C with the limit", files[0]["rows"], with_limit)
    )
    for new, old in ANSWER_PAIRS:
        names = list(ANSWERS.values())
        lines.append(
            "- " + luck_line(names[new], names[old], files[new]["rows"], files[old]["rows"])
        )
    return lines


def time_line(times, reranker_median):
    """The seconds of the answer step. Only the run of single questions counts: the answer files
    were made with four questions at once, so their seconds say nothing about one user."""
    medians = ", ".join(f"{k} pieces {v['median']} s" for k, v in times["seconds"].items())
    return (
        f"Time for one question alone ({times['note']}, {len(times['questions'])} questions, "
        f"median of the answer step): {medians}. The reranker adds about {reranker_median} s "
        "for 50 pieces on the graphics card. The seconds inside the answer files are not used, "
        "because four questions ran at once."
    )


def phase_5_numbers():
    scores = load("phase-5-scores.json")
    parts = [
        [failure_line(load("phase-5-failures.json"))],
        retrieval_table(scores),
        luck_lines(scores),
        answer_numbers(),
        [time_line(load("phase-5-times.json"), scores["qwen3-gpu"]["seconds"]["median"])],
    ]
    return "\n\n".join("\n".join(part) for part in parts)
