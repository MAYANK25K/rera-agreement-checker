"""Writes the phase 10 part of the README: each famous extra against today's way, and kept or removed.

evals/fill_readme.py calls it. The numbers come from the phase-10 files in evals/results/; the two results
that need a model run come from evals/phase_10_runs.py. The decisions follow the rules that were written
before the runs, so nobody picks a word by hand.
"""

from evals.phase_10_runs import agent_files, agent_row, load, row, stop_files, stop_text

P10_START, P10_END = "<!-- phase 10: start -->", "<!-- phase 10: end -->"
IN_50 = "whole label in the 50 pieces"


def search_rows():
    links, pages = load("phase-10-links-scores.json"), load("phase-10-pages-scores.json")
    lines = []
    for way, name in (("out", "Follow links outward"), ("both", "Follow links both ways")):
        w = links["ways"][way]
        net = w["reached"] - links["today"]
        keep = w["gap"][0] > 0 and net > links["luck_best"]
        measure = "whole label in the 8 pieces"
        lines.append(row(name, measure, links["today"], w["reached"], w["gap"], keep))
    for file, name in (
        ("embedding-trained", "Embedding trained on our texts"),
        ("late", "Late interaction"),
    ):
        ways = load(f"phase-10-{file}-scores.json")["ways"]
        for way, how in (("alone", "alone"), ("joined", "joined with today's list")):
            w, today = ways[way], ways["today"]["reached"]["50"]
            keep = w["more_than_luck"]
            lines.append(row(f"{name}, {how}", IN_50, today, w["reached"]["50"], w["gap"], keep))
    now = (pages["today"], pages["page_images"], pages["gap"], pages["more_than_luck"])
    return [*lines, row("Search on page pictures", "a label page in the first 5 pages", *now)]


def luck_text():
    links, trained, late = (
        load(f"phase-10-{n}-scores.json") for n in ("links", "embedding-trained", "late")
    )
    return (
        f"The search rows count {links['questions']} questions. Useless ways win this many by luck: "
        f"links {links['luck_best']}, trained embedding {trained['luck_best']['50']}, late "
        f"interaction {late['luck_best']['50']}. An extra must win more than that."
    )


def first_8_lines():
    """Not part of the rule: the first 8 pieces when no reranker follows."""
    trained, late = (
        load(f"phase-10-{n}-scores.json")["ways"] for n in ("embedding-trained", "late")
    )
    lines = ["| First search, no reranker | Whole label in the first 8 pieces |", "|---|---|"]
    lines.append(f"| Today's | {trained['today']['reached']['8']} |")
    for name, ways in (("Trained embedding", trained), ("Late interaction", late)):
        for way in ("alone", "joined"):
            lines.append(f"| {name}, {way} | {ways[way]['reached']['8']} |")
    with_reranker = load("phase-10-links-scores.json")["today"]
    return [*lines, f"| For comparison: today's with the reranker | {with_reranker} |"]


def cache_text():
    words, vectors = (load(f"phase-10-similar-cache-{n}.json") for n in ("words", "vectors"))
    return (
        f"Of {words['look_alike_pairs']} pairs that look alike and mean something else, the closest "
        f"has {words['closest_look_alike']} by words and {vectors['closest_look_alike']} by meaning "
        f"(1 is equal). Of {words['same_pairs']} pairs with the same meaning, "
        f"{words['same_pairs_above_it']} and {vectors['same_pairs_above_it']} lie above it."
    )


def phase_10_numbers():
    repeated = load("phase-10-repeated-searches.json")
    head = "| Extra | Measure | Today | With the extra | Likely range, points | Decision |"
    lines = [head, "|---|---|---|---|---|---|", agent_row(*agent_files()), *search_rows()]
    lines += ["", luck_text(), "", *first_8_lines(), "", f"**Similar questions.** {cache_text()}"]
    lines.append(
        f"\n**Repeated search line.** {repeated['searched_twice']} questions were searched twice, and "
        f"in {repeated['same_line_twice']} the second line was the same as the first. "
        + stop_text(*stop_files())
    )
    return "\n".join(lines)
