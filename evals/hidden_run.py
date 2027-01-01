"""Runs the app on the hidden questions, once in phase 8 and once in phase 12, and keeps every row hidden.

Run by hand: uv run python -m evals.hidden_run answers|judge|sizes [WORKERS] [final | daily ROWS]. Each step
checks its model. Rows are saved as they come inside evals/hidden/; only totals by group go to
evals/results/, nothing else is printed. "daily ROWS" runs the steps on daily questions, as a test.
"""

import sys

from app import llm
from app.ask import searched_documents, searcher
from app.db import connect
from evals import judge
from evals.check_labels import read_rows
from evals.compare_questions import TOKENS
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.judge_tests import JUDGE_TOKENS, TEMPLATE, run
from evals.run_f import answer_row
from evals.trust_scores import OUTSIDE, share

EVALS = RESULTS.parent
HIDDEN = EVALS / "hidden"
TEST = EVALS.parent / "private" / "phase-8-hidden-test"
ASKED = [HIDDEN / "questions.csv", HIDDEN / "questions_disagree.csv"]
PLACES = {
    "hidden": {
        "questions": ASKED,
        "rows": HIDDEN / "phase-8-answers.json",
        "totals": RESULTS / "phase-8-hidden.json",
    },
    # The second and last use, with the finished app.
    "final": {
        "questions": ASKED,
        "rows": HIDDEN / "phase-12-answers.json",
        "totals": RESULTS / "phase-12-hidden.json",
    },
    "daily": {
        "questions": [EVALS / "questions.csv"],
        "rows": TEST / "rows.json",
        "totals": TEST / "totals.json",
    },
}
WINNER = RESULTS / "phase-7-answers-search.json"
SECOND_SOURCE = {"doc_2": "", "page_2": "", "quote_2": ""}  # a file may leave them out


def load_questions(files, count=None):
    """The rows of the question files. A row whose labeller was not sure is left out and counted."""
    rows = [SECOND_SOURCE | row for file in files for row in read_rows(file)][:count]
    sure = [row for row in rows if row.get("sure", "yes") == "yes"]
    return sure, len(rows) - len(sure)


def check_model(step):
    saved = read_json(WINNER)
    wanted = saved["model"] if step == "answers" else saved["judge"]["model"]
    if llm.model_name() != wanted:
        raise SystemExit(f"The chat server must run {wanted} for the step {step}.")


def safe_verdict(row):
    """A judge reply that does not parse is kept apart from a fail: it says nothing about the answer."""
    try:
        return judge.verdict(row["done"]["answer"], row["label"]["facts"])
    except ValueError:
        return {"reason": "Code: the judge did not finish its reply.", "pass": None}


def step_answers(state, workers, path, show):
    tokens = read_json(TOKENS)
    jobs = [(i, "answer") for i, r in state["rows"].items() if "answer" not in r["done"]]
    with connect() as conn:
        # The app's own search: meaning, 50 pieces, the reranker keeps 8, a second search allowed.
        search = searcher(conn, searched_documents())

        def one(row, _):
            return answer_row(row["label"], search(row["label"]["question"]), search, tokens)

        run(state, "done", jobs, one, workers, path, show)


def step_judge(state, workers, path, show):
    rows = state["rows"].items()
    jobs = [(i, "verdict") for i, r in rows if "answer" in r["done"] and "verdict" not in r["done"]]
    run(state, "done", jobs, lambda row, _: safe_verdict(row), workers, path, show)


def longest_judge(state):
    """Longest judge prompt plus reply in tokens of the server that runs now: one number, no row."""
    done = [(r["label"]["facts"], r["done"]["answer"]) for r in state["rows"].values() if r["done"]]
    texts = [judge.RULES + a["question"] + facts + a["answer"] for facts, a in done]
    return max(llm.count_tokens(text) for text in texts) + JUDGE_TOKENS + TEMPLATE


def totals(state):
    """Counts only: no id, question or answer, so the file can be shown to anyone."""
    done = [r["done"] for r in state["rows"].values()]
    answers = [d["answer"] for d in done if "answer" in d]
    judged = [(d["answer"], d["verdict"]["pass"]) for d in done if "verdict" in d]
    marked = [(a, p) for a, p in judged if p is not None]
    reached = [a["quote_reached"] for a in answers if a["quote_reached"] is not None]
    groups = dict.fromkeys(a["group"] for a, _ in marked)
    return {
        "questions": len(done),
        "unsure_left_out": state["unsure_left_out"],
        "answered": len(answers),
        "judged": len(marked),
        "broken_verdicts": len(judged) - len(marked),
        "right": share(p for _, p in marked),
        "right_by_group": {g: share(p for a, p in marked if a["group"] == g) for g in groups},
        "confident_and_wrong": sum(not p and not a["refused"] for a, p in marked),
        "refused_and_should": share(a["refused"] for a in answers if a["group"] == OUTSIDE),
        "refused_and_should_not": share(a["refused"] for a in answers if a["group"] != OUTSIDE),
        "not_sure": sum(a["status"] == "not sure" for a in answers),
        "searched_again": sum(bool(a["searches"]) for a in answers),
        "quote_reached": share(reached),
        # Tells search apart from reading: was the answer wrong although the rule reached the model?
        "right_when_quote_reached": share(p for a, p in marked if a["quote_reached"]),
        "right_when_quote_not_reached": share(p for a, p in marked if a["quote_reached"] is False),
    }


def main(step, workers="1", where="hidden", count=None):
    place = PLACES[where]
    if where == "daily":
        TEST.mkdir(parents=True, exist_ok=True)
    if place["rows"].exists():
        state = read_json(place["rows"])
    else:
        questions, unsure = load_questions(place["questions"], int(count) if count else None)
        rows = {row["id"]: {"label": row, "done": {}} for row in questions}
        state = {"unsure_left_out": unsure, "rows": rows}
    if step == "sizes":
        print("judge:", longest_judge(state))
        return
    check_model(step)
    step_do = {"answers": step_answers, "judge": step_judge}[step]
    try:
        step_do(state, int(workers), place["rows"], where == "daily")
    except Exception as error:
        if where == "daily":
            raise
        # An error message can hold a question or an answer, so only its kind is shown.
        raise SystemExit(f"The step stopped with {type(error).__name__}.") from None
    write_json(place["totals"], totals(state))
    print(read_json(place["totals"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
