"""Tests the judge for three weak spots: long answers, the order inside an answer, its own style.

Run by hand: uv run python -m evals.judge_tests STEP [WORKERS] [ROWS]. restyle needs the answer or
the judge model on the chat server, judge the judge model, sizes any model; ROWS is for a trial.
The changes are in evals/changed_answers.py. Rows are saved as they come, so a run goes on later.
"""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

from app import llm
from evals import judge
from evals.agreement import ANSWERS, MARKS
from evals.changed_answers import (
    RESTYLE_TOKENS,
    RULES,
    VERSION,
    kept_facts,
    longer,
    reordered,
    restyle,
)
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json

STATE = RESULTS / "phase-8-judge-tests.json"
JUDGE_TOKENS = 300  # as in evals/judge.ask
TEMPLATE = 50  # the chat template adds a few tokens around each message


def variants(row):
    """Every text the judge reads for one row: the first answer again, and each changed one."""
    texts = {
        "again": row["answer"],
        "long": longer(row["answer"]),
        "order": reordered(row["answer"]),
    }
    # Worked out each time, so a better check never meets an old saved answer.
    restyled = row["restyled"].items()
    kept = {
        s: r["text"]
        for s, r in restyled
        if not r["cut_off"] and kept_facts(row["answer"], r["text"])
    }
    return texts | kept


def mark(row, text):
    """A reply that does not parse is kept apart from a fail: it says nothing about the answer."""
    try:
        return judge.ask(row["question"], row["facts"], text)
    except ValueError:
        return {"reason": "Code: the judge did not finish its reply.", "pass": None}


def run(state, place, jobs, work, workers, path=None, show=True):
    """jobs are (id, key) pairs; work(row, key) gives the result. Each result is saved at once into
    `path` (this file's STATE if not given). show=False prints nothing, for rows that stay hidden."""
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(work, state["rows"][i], key): (i, key) for i, key in jobs}
        for done, future in enumerate(as_completed(futures), 1):
            i, key = futures[future]
            state["rows"][i][place][key] = future.result()
            write_json(path or STATE, state)
            print(f"{i} {key}" if show else f"{done} of {len(jobs)}", flush=True)


def judge_jobs(state, ids):
    rows = state["rows"]
    return [(i, key) for i in ids for key in variants(rows[i]) if key not in rows[i]["verdicts"]]


def step_restyle(state, workers, ids):
    server = llm.model_name()
    style = {state["answer_model"]: "answer_style", state["judge_model"]: "judge_style"}.get(server)
    if not style:
        raise SystemExit(f"{server} wrote neither the answers nor the verdicts.")
    jobs = [(i, style) for i in ids if style not in state["rows"][i]["restyled"]]
    run(state, "restyled", jobs, lambda row, _: restyle(row["answer"]), workers)


def step_judge(state, workers, ids):
    if llm.model_name() != state["judge_model"]:
        raise SystemExit(f"The chat server must run {state['judge_model']}, the judge of phase 7.")
    run(
        state, "verdicts", judge_jobs(state, ids), lambda r, key: mark(r, variants(r)[key]), workers
    )


def step_sizes(state, ids):
    """Longest prompt plus reply of each job, in tokens of the model that runs now."""
    rows = [state["rows"][i] for i in ids]
    longest = max(llm.count_tokens(RULES + r["answer"]) for r in rows)
    print("restyle:", longest + RESTYLE_TOKENS + TEMPLATE)
    texts = [r["question"] + r["facts"] + t for r in rows for t in variants(r).values()]
    longest = max(llm.count_tokens(judge.RULES + t) for t in texts)
    print("judge:", longest + JUDGE_TOKENS + TEMPLATE)


def new_state():
    """The marked answers whose verdict came from the judge model (code decides some refusals)."""
    saved = read_json(RESULTS / ANSWERS)
    with MARKS.open(encoding="utf-8", newline="") as file:
        marks = {m["id"]: m["mark"] for m in csv.DictReader(file) if m["mark"] != "unsure"}
    facts = {r["id"]: r["facts"] for r in read_rows(MARKS.parent / "questions.csv")}
    rows = {
        r["id"]: {
            **{k: r[k] for k in ("group", "question", "answer")},
            "facts": facts[r["id"]],
            "labeller": marks[r["id"]] == "pass",
            "first": r["verdict"]["pass"],
            "restyled": {},
            "verdicts": {},
        }
        for r in saved["rows"]
        if r["id"] in marks and not r["verdict"]["reason"].startswith("Code:")
    }
    models = {"answer_model": saved["model"], "judge_model": saved["judge"]["model"]}
    return (
        {"answers": ANSWERS, "judge_prompt": judge.VERSION, "restyle_prompt": VERSION}
        | models
        | {"rows": rows}
    )


def main(step, workers="1", count=None):
    state = read_json(STATE) if STATE.exists() else new_state()
    ids = list(state["rows"])[: int(count) if count else None]
    if step == "sizes":
        return step_sizes(state, ids)
    {"restyle": step_restyle, "judge": step_judge}[step](state, int(workers), ids)


if __name__ == "__main__":
    main(*sys.argv[1:])
