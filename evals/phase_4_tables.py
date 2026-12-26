"""Writes the phase 4 tables for the README: ways to search, luck checks, names and the "not found" limit.

evals/fill_readme.py calls it. Every number comes from evals/results/phase-4-search.json and
phase-4-failures.json, so nobody types one by hand.
"""

import json
import statistics
from pathlib import Path

from evals.metrics import bootstrap_gap

RESULTS = Path(__file__).parent / "results"
P4_START, P4_END = "<!-- phase 4: start -->", "<!-- phase 4: end -->"
WAYS = {
    "meaning": "Meaning, qwen3-embedding 0.6B, exact search (kept)",
    "words": "Words, BM25",
    "words-stop": "Words, BM25 without stop words",
    "ts-rank": "Words, PostgreSQL ts_rank",
    "meaning+words": "Meaning and BM25, joined by place",
    "meaning+words-stop": "Meaning and BM25 without stop words, joined",
    "meaning-twice+words": "Meaning counted twice, and BM25, joined",
    "meaning+ts-rank": "Meaning and ts_rank, joined",
    "bge-m3": "Meaning with bge-m3 instead",
    "context+meaning": "Meaning, with a context line",
    "context+words": "Words, with a context line",
    "context+meaning+words": "Both joined, with a context line",
    "meaning-all": "Meaning, with the replaced documents back in",
    "hnsw": "Same, with an HNSW index",
}
# "new way", "old way": the comparisons that matter for what we keep.
PAIRS = [
    ("words", "meaning"),
    ("meaning+words", "meaning"),
    ("meaning-twice+words", "meaning"),
    ("meaning+words-stop", "meaning"),
    ("words-stop", "words"),
    ("words", "ts-rank"),
    ("meaning+words", "meaning+ts-rank"),
    ("bge-m3", "meaning"),
    ("context+meaning", "meaning"),
    ("context+meaning+words", "meaning"),
    ("context+meaning+words", "meaning+words"),
    ("meaning-all", "meaning"),
    ("hnsw", "meaning-all"),
]
MEASURES = {"1500": "1,500 tokens", "3000": "3,000 tokens", "pool": "first 40 pieces"}
PHRASES = {"{}": "only the name", "What does {} say?": '"What does ... say?"'}


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def ways_table(methods):
    head = "| Way to search | Reached at 1,500 tokens | Reached at 3,000 tokens | Quote in the first 40 pieces | Right piece in the top 5 | Median milliseconds |"
    lines = [head, "|---|---|---|---|---|---|"]
    for key, title in WAYS.items():
        m = methods[key]
        lines.append(
            f"| {title} | {m['reached_1500']} | {m['reached_3000']} | {m['reached_pool']} "
            f"| {m['hit_at_5']} | {m['median_ms']:g} |"
        )
    return lines


def luck_table(methods):
    def reached(key, measure):
        return [int(r["reached"][measure]) for r in methods[key]["rows"] if r["sourced"]]

    lines = [
        "| New way against old way | " + " | ".join(MEASURES.values()) + " |",
        "|---|---|---|---|",
    ]
    for new, old in PAIRS:
        cells = []
        for measure in MEASURES:
            a, b = reached(new, measure), reached(old, measure)
            low, high = bootstrap_gap(a, b)
            luck = "not proven" if low <= 0 <= high else "more than luck"
            cells.append(f"{sum(a) - sum(b):+d} ({low * 100:.1f} to {high * 100:.1f}), {luck}")
        lines.append(f"| {WAYS[new]} against {WAYS[old]} | " + " | ".join(cells) + " |")
    return lines


def names_table(failures):
    lines = [
        "| The question is | Pieces | Meaning | Words, BM25 | Joined |",
        "|---|---|---|---|---|",
    ]
    for key, label in (("names", "plain"), ("names_with_context_line", "with a context line")):
        for phrase, title in PHRASES.items():
            found = failures[key][phrase]
            lines.append(
                f"| {title} | {label} | {found['meaning']} | {found['words']} | {found['meaning+words']} |"
            )
    return lines


def limit_lines(failures, search):
    rows = search["methods"]["meaning"]["rows"]
    inside = [r["top_score"] for r in rows if r["sourced"]]
    nothing_fits = [r for r in rows if r["group"] == "not in the documents"]
    outside = [r["top_score"] for r in nothing_fits]
    returned = sum(r["returned"] > 0 for r in nothing_fits)
    first = (
        f"Best cosine of a question that the documents answer: median {statistics.median(inside):.3f}, "
        f"lowest {min(inside):.3f}. Of a question that they cannot answer: median "
        f"{statistics.median(outside):.3f}, highest {max(outside):.3f}. "
        f"Meaning search still returned pieces for {returned} of those {len(nothing_fits)} questions."
    )
    lines = [first]
    for way, unit in (("limit_meaning", "cosine"), ("limit_words", "BM25 score")):
        for fold in failures[way]["folds"]:
            refused_share, kept_share = fold["on_other_half"]
            n_out, n_in = fold["refuse_questions"][1], fold["answer_questions"][1]
            lines.append(
                f"- {unit} limit {fold['limit']:.3f}, chosen on one half of the questions: on the "
                f"other half it said 'not found' for {round(refused_share * n_out)} of {n_out} "
                f"questions that the documents cannot answer, and kept {round(kept_share * n_in)} "
                f"of {n_in} that they can answer."
            )
    return lines


def size_lines(failures, search):
    """The sizes behind the numbers, so no prose has to repeat them by hand."""
    rows = search["methods"]["meaning"]["rows"]
    sourced = [r for r in rows if r["sourced"]]
    fold = failures["limit_meaning"]["folds"][0]
    hnsw = search["methods"]["hnsw"]
    papers = failures["names"]["{}"]["meaning"].split("/")[1]
    text = (
        f"Sizes: {len(sourced)} questions with a source, of which {sum(r['named'] for r in sourced)} "
        f"name a paper such as 'Order 38/2022'. The name test has {papers} papers. The limit for "
        f"'not found' was measured with {sum(fold['refuse_questions'])} questions that the documents "
        f"cannot answer ({fold['refuse_questions'][0]} in each half) and "
        f"{sum(fold['answer_questions'])} that they can answer. The HNSW index took "
        f"{hnsw['build_seconds']:g} seconds to build, and the planner used it: {hnsw['planner_used_index']}."
    )
    return [text]


def phase_4_numbers():
    search, failures = load("phase-4-search.json"), load("phase-4-failures.json")
    parts = [ways_table(search["methods"]), luck_table(search["methods"])]
    parts += [names_table(failures), limit_lines(failures, search), size_lines(failures, search)]
    return "\n\n".join("\n".join(part) for part in parts)
