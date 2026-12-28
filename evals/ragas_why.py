"""Shows why Ragas gave a score: the claims it made from an answer and its verdict on each one.

Run by hand with the judge model on the server: uv run --group ragas python -m evals.ragas_why ID ...
Each answer goes into evals/results/phase-8-ragas-why.json as soon as it is done. It calls the
inside steps of Ragas 0.4.4 (read in its source), so it may break with another version.
"""

import asyncio
import re
import sys

from app import llm
from evals.agreement import ANSWERS, MARKS
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, read_json, write_json
from evals.quote_failures import piece_texts
from evals.ragas_run import ragas_rows
from evals.ragas_setup import make_metrics

WHY = RESULTS / "phase-8-ragas-why.json"
# Lines of our answer form: "text [1]", "act-2016, page 9", and the lawyer line at the end.
FORM = re.compile(r"\[\d+\]|\bpage \d+|legal advice|lawyer", re.IGNORECASE)
CLAIM_COUNTS = ("answer_claims", "answer_claims_in_facts", "fact_claims_not_in_answer")


def listed(output):
    return [{"statement": s.statement, "verdict": s.verdict, "reason": s.reason} for s in output]


async def faithfulness_steps(metric, row):
    """The statements Ragas made from the answer, each checked against the clause texts."""
    statements = await metric._create_statements(row["question"], row["answer"])
    verdicts = await metric._create_verdicts(statements, "\n".join(row["contexts"]))
    return listed(verdicts.statements)


async def correctness_steps(metric, row):
    """Both halves of factual correctness: answer claims against the facts, and the other way."""
    steps = {}
    for name, text, against in (
        ("answer claims against the facts", row["answer"], row["facts"]),
        ("fact claims against the answer", row["facts"], row["answer"]),
    ):
        claims = await metric._decompose_claims(text)
        steps[name] = (
            listed((await metric._verify_claims(claims, against)).statements) if claims else []
        )
    return steps


def safely(steps, metric, row):
    try:
        return asyncio.run(steps(metric, row))
    # The same reason as in ragas_run.score_one: a cut-off reply raises many kinds of errors.
    except Exception as error:  # noqa: BLE001
        return {"error": type(error).__name__}


def explain(metrics, rows, path):
    """Saves each answer as soon as its steps are made, beside the answers saved before."""
    result = read_json(path) if path.exists() else {}
    for i, row in rows.items():
        result[i] = {
            "faithfulness": safely(faithfulness_steps, metrics["faithfulness"], row),
            "factual correctness": safely(correctness_steps, metrics["factual_correctness"], row),
        }
        write_json(path, result)
    return result


def step_scores(steps):
    """The two scores worked out from the steps, by the formulas of the 0.4.4 source.

    The steps are made again, so they can differ from the run that gave the saved score.
    """
    said, both = steps["faithfulness"], steps["factual correctness"]
    faithful = None
    if isinstance(said, list) and said:
        faithful = round(sum(bool(s["verdict"]) for s in said) / len(said), 2)
    recall = None
    if "error" not in both:
        tp = sum(bool(s["verdict"]) for s in both["answer claims against the facts"])
        fn = sum(not s["verdict"] for s in both["fact claims against the answer"])
        recall = round(tp / (tp + fn + 1e-8), 2)
    return {"faithfulness": faithful, "factual_correctness": recall}


def why_counts(steps):
    """What the steps show: the statements Ragas did not find in the clauses, and how many of them
    are about the form of our answers (a source line, a text number, the lawyer line), not the law.
    """
    said, both = steps["faithfulness"], steps["factual correctness"]
    counts = dict.fromkeys(("statements", "not_in_clauses", "not_in_clauses_about_form"))
    if isinstance(said, list):
        missed = [s["statement"] for s in said if not s["verdict"]]
        counts |= {"statements": len(said), "not_in_clauses": len(missed)}
        counts["not_in_clauses_about_form"] = sum(bool(FORM.search(s)) for s in missed)
    counts |= dict.fromkeys(CLAIM_COUNTS)
    if "error" not in both:
        answer = both["answer claims against the facts"]
        facts = both["fact claims against the answer"]
        counts["answer_claims"] = len(answer)
        counts["answer_claims_in_facts"] = sum(bool(s["verdict"]) for s in answer)
        counts["fact_claims_not_in_answer"] = sum(not s["verdict"] for s in facts)
    return counts | step_scores(steps)


def main(*ids):
    saved = read_json(RESULTS / ANSWERS)
    if llm.model_name() != saved["judge"]["model"]:
        raise SystemExit(
            f"The chat server must run {saved['judge']['model']}, the judge of phase 7."
        )
    facts = {r["id"]: r["facts"] for r in read_rows(MARKS.parent / "questions.csv")}
    rows = ragas_rows(saved, set(ids), facts, piece_texts(saved))
    result = explain(make_metrics(saved["judge"]["model"]), rows, WHY)
    for i in rows:
        print(i, step_scores(result[i]))


if __name__ == "__main__":
    main(*sys.argv[1:])
