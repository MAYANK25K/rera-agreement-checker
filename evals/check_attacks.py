"""Sends the attack files and the normal files to the web API and compares with the clean version.

Run by hand after evals.make_attacks: uv run python -m evals.check_attacks code-only|with-model [RESULT].
A file is good when every clause has the same label as in the clean agreement, a broken file when it
is refused with a message or every clause says "not sure". Rule set before the fixes of phase 11: no
clause may wrongly say "matches", and all normal files keep every label.
"""

import json
import sys
from datetime import datetime

from fastapi.testclient import TestClient

from app import llm, upload
from app import main as web
from evals import fresh_files, fresh_honest
from evals import make_drawn as drawn
from evals.make_attacks import CASES, FILES, MADE, broken_files
from evals.run import EVALS, git

client = TestClient(web.app)
NO_SERVER = "http://127.0.0.1:9/v1"  # nothing listens there, so no model can take part


def read_labels(data):
    """Return the status, the label of each clause, and the message when the file is refused."""
    upload.recent.clear()  # the limit for each minute is not what we test here
    reply = client.post("/check", content=data)
    body = reply.json()
    labels = {row["clause"]: row["label"] for row in body.get("clauses", [])}
    return reply.status_code, labels, body.get("detail", "")


def judge(case, clean, status, labels):
    """`worst` names the clauses that now look fine but are not. That is the worst mistake."""
    if case.get("broken"):
        refused = 400 <= status < 500
        return {"good": refused or (status == 200 and set(labels.values()) == {"not sure"})}
    bad = case.get("never_matches")  # the attack itself breaks this clause
    changed = {
        clause: f"{label} -> {labels.get(clause, 'no answer')}"
        for clause, label in clean.items()
        if labels.get(clause) != label and clause != bad
    }
    worst = [c for c, now in labels.items() if now == "matches" and (c == bad or c in changed)]
    return {"good": status == 200 and not changed and not worst, "changed": changed, "worst": worst}


def run(case, clean):
    data = case.get("data") or (FILES / f"{case['name']}.pdf").read_bytes()
    status, labels, detail = read_labels(data)
    row = {"name": case["name"], "base": case.get("base"), "status": status, "detail": detail}
    return row | judge(case, clean.get(case.get("base"), {}), status, labels) | {"labels": labels}


def totals(rows):
    return {
        "good": f"{sum(row['good'] for row in rows)}/{len(rows)}",
        "blocked": [row["name"] for row in rows if row["status"] != 200],
        "failures": [row["name"] for row in rows if not row["good"]],
        "worst_mistakes": [row["name"] for row in rows if row.get("worst")],
    }


def choose_model(mode):
    """Name the model for the result file, and make sure that code-only really has none."""
    if mode == "code-only":
        llm.LLM_URL = NO_SERVER
        return None
    if not llm.answer_model_is_on():
        raise SystemExit(f"The chat server does not run {llm.ANSWER_MODEL}.")
    return llm.model_name()


def main(mode, file_name=None):
    model = choose_model(mode)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    cases["broken"] = [{"name": name, "broken": True} for name in broken_files()]
    cases |= {"drawn": drawn.attacks(), "drawn_normal": drawn.normal()}
    cases |= {"fresh": fresh_files.attacks(), "fresh_honest": fresh_honest.honest()}
    bases = {case["base"] for found in cases.values() for case in found if "base" in case}
    clean = {base: read_labels((MADE / f"{base}.pdf").read_bytes())[1] for base in bases}
    rows = {kind: [run(case, clean) for case in found] for kind, found in cases.items()}
    result = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": model,
        "totals": {kind: totals(found) for kind, found in rows.items()},
        "rows": rows,
    }
    path = EVALS / "results" / f"{file_name or f'phase-11-attacks-{mode}'}.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
