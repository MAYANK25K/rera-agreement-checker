"""Builds the static demo page from the saved results: web/demo/data.json, then web/dist-demo/.

Run after any result changes: uv run python -m evals.demo_page. No model, no database and no
Node.js. Only our own made agreements are shown, and code checks them again here.
evals/demo_checker.py adds what the page needs to check a visitor's PDF in the browser. This only
writes files. .github/workflows/demo.yml runs it and puts them online.
"""

import json
import shutil

from app.check import check_agreement
from app.deciding_words import lacks, words
from data.get_docs import DATA
from evals import demo_checker
from evals.check_agreements import FOLDER, about_run, count_right, is_worst
from evals.check_labels import read_rows
from evals.demo_questions import questions, source_link
from evals.demo_scores import CHECKS, score_rows, score_run
from evals.phase_7_tables import load

WEB = DATA.parent / "web"
PAGE = WEB / "dist-demo"
SHARED = ["words.js", "report.js"]
# Three agreements with invented names for a visitor without a PDF. They are not test data.
EXAMPLES = DATA.parent / "evals" / "examples"
RULE = (
    "The first agreement with a clause that differs, the first with a missing clause, and the one "
    "where our results are furthest from the answer key."
)


def check_made():
    """Every made agreement with our eight results, each next to the label of the answer key."""
    checks = {}
    for label in read_rows(FOLDER / "made.csv"):
        checks.setdefault(label["agreement"], {})[label["clause"]] = label["label"]
    for name, expected in checks.items():
        rows = check_agreement(FOLDER / "made" / f"{name}.pdf")
        checks[name] = [
            row | {"expected": expected[row["clause"]]} | source_link(row["doc"]) for row in rows
        ]
    return checks


def stop_if_old(checks, saved):
    """The score table is from a saved file. It must say the same as the checks on the page."""
    now = count_right([row for rows in checks.values() for row in rows])
    if now != saved["right"]:
        raise SystemExit(
            f"{CHECKS} is older than the code: it says {saved['right']} and the code now gets "
            f"{now}. Run evals.check_with_model again, or name the newer file in demo_scores.py."
        )


def pick_agreements(checks):
    """See RULE. "Matches" for a changed clause is the worst mistake, so it counts before all others."""

    def first_with(label):
        return next((name for name, rows in checks.items() if label in labels(rows)), None)

    def mistakes(name):
        rows = checks[name]
        wrong = sum(row["label"] != row["expected"] for row in rows)
        return sum(map(is_worst, rows)), wrong

    picked = [first_with("differs"), first_with("missing"), max(checks, key=mistakes)]
    return [name for name in dict.fromkeys(picked) if name]


def labels(rows):
    return {row["label"] for row in rows}


def shown(name, rows):
    """`marks` are the words that decide each result, so the page can name them."""
    marks = {row["clause"]: {"words": words(row), "lacks": lacks(row)} for row in rows}
    return {"name": name, "right": count_right(rows), "rows": rows, "marks": marks}


def build():
    checks = check_made()
    stop_if_old(checks, load(CHECKS)["made"]["code_only"])
    run = about_run(None)
    return {
        "check_run": {"date": run["date"][:10], "commit": run["commit"], "rule": RULE},
        "agreements": [shown(name, checks[name]) for name in pick_agreements(checks)],
        "scores": score_rows(),
        "score_run": score_run(),
    } | questions()


def copy_page():
    """The page is plain HTML, CSS and JavaScript. It shares the words and the report with the app."""
    shutil.rmtree(PAGE, ignore_errors=True)
    shutil.copytree(WEB / "demo", PAGE, ignore=shutil.ignore_patterns("*.test.js"))
    for name in SHARED:
        shutil.copy(WEB / "src" / name, PAGE)
    shutil.copytree(EXAMPLES / "made", PAGE / "examples")
    demo_checker.build(PAGE / "python")


def main():
    text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
    (WEB / "demo" / "data.json").write_text(text, encoding="utf-8")
    copy_page()
    print("The page is in", PAGE)


if __name__ == "__main__":
    main()
