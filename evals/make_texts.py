"""Asks the chat model for the new question texts of phase 6, once per way and question.

Run once by hand on 2026-12-27 (uv run python -m evals.make_texts); the result is
evals/results/phase-6-texts.json. Do not run it again for phase 6: every score uses that file.
A question file as argument gives only its rewrites, in
evals/results/accuracy-texts-FILE.json. Four requests at once, so the seconds are not times per question.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from app import llm
from evals.check_labels import read_rows

EVALS = Path(__file__).parent
TEXT, YEAR = {"type": "string"}, {"type": ["integer", "null"]}
KINDS = {"type": "string", "enum": ["act", "rules", "order", "faq"]}
ROUTES = {"type": "string", "enum": ["paper", "process", "law", "outside"]}
PARTS = {"type": "array", "items": TEXT, "minItems": 1, "maxItems": 3}
FILTER_TYPES = {"type": "array", "items": KINDS, "maxItems": 4}
METHODS = {
    "rewrite": (80, {"question": TEXT}),
    "versions": (200, {"law": TEXT, "plain": TEXT, "heading": TEXT}),
    "split": (160, {"parts": PARTS}),
    "step_back": (80, {"question": TEXT}),
    "imagined_answer": (220, {"passage": TEXT}),
    "filters": (60, {"types": FILTER_TYPES, "from_year": YEAR, "to_year": YEAR}),
    "route": (20, {"route": ROUTES}),
}


def ask(job):
    """One model call. The first line of a prompt file is its version, the rest the system message."""
    method, row = job
    version, rules = (EVALS / "prompts" / f"{method}.txt").read_text("utf-8").split("\n", 1)
    most, fields = METHODS[method]
    schema = {"type": "object", "properties": fields, "required": list(fields)}
    form = {"type": "json_schema", "json_schema": {"name": method, "schema": schema}}
    messages = [{"role": "system", "content": rules}, {"role": "user", "content": row["question"]}]
    text, usage = llm.chat(messages, max_tokens=most, response_format=form)
    try:
        output = json.loads(text)
    except ValueError:
        output = None
    return {"id": row["id"], "method": method, "prompt": version, "output": output} | {
        "raw": None if output else text,
        "tokens": usage["completion_tokens"],
    }


def main(asked_file=None):
    """With a question file: only the rewrite, into a file of its own."""
    rows = read_rows(EVALS / (asked_file or "questions.csv"))
    methods = ["rewrite"] if asked_file else METHODS
    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(ask, [(m, r) for m in methods for r in rows]))
    result = {"date": datetime.now().isoformat(timespec="seconds"), "model": llm.model_name()}
    name = f"accuracy-texts-{Path(asked_file).stem}" if asked_file else "phase-6-texts"
    path = EVALS / "results" / f"{name}.json"
    path.write_text(
        json.dumps(result | {"rows": done}, indent=1, ensure_ascii=False) + "\n", "utf-8"
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
