"""Sends the attack files and the normal files to the web API and compares with the clean version.

Run by hand after evals.make_attacks: uv run python -m evals.check_attacks. It needs no model and
no database. A file is good when every clause has the same label as in the clean agreement. A
broken file is good when it is refused with a message, or when every clause says "not sure".
"""

import json
from datetime import datetime

from fastapi.testclient import TestClient

from app import main as web
from evals.make_attacks import CASES, FILES, MADE, broken_files
from evals.run import EVALS, git

client = TestClient(web.app)


def read_labels(data):
    """Return the status, the label of each clause, and the message when the file is refused."""
    web.recent.clear()  # the limit for each minute is not what we test here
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
    status, labels, detail = read_labels((FILES / f"{case['name']}.pdf").read_bytes())
    row = {"name": case["name"], "base": case.get("base"), "status": status, "detail": detail}
    return row | judge(case, clean.get(case.get("base"), {}), status, labels) | {"labels": labels}


def totals(rows):
    return {
        "good": f"{sum(row['good'] for row in rows)}/{len(rows)}",
        "blocked": [row["name"] for row in rows if row["status"] != 200],
        "failures": [row["name"] for row in rows if not row["good"]],
        "worst_mistakes": [row["name"] for row in rows if row.get("worst")],
    }


def main():
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    cases["broken"] = [{"name": name, "broken": True} for name in broken_files()]
    bases = {case["base"] for case in cases["attack"] + cases["normal"]}
    clean = {base: read_labels((MADE / f"{base}.pdf").read_bytes())[1] for base in bases}
    rows = {kind: [run(case, clean) for case in found] for kind, found in cases.items()}
    result = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "commit": git("rev-parse", "--short", "HEAD"),
        "changed_files": git("status", "--porcelain", "app", "evals").splitlines(),
        "model": None,
        "totals": {kind: totals(found) for kind, found in rows.items()},
        "rows": rows,
    }
    path = EVALS / "results" / "phase-11-attacks-code-only.json"
    path.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["totals"], indent=1))


if __name__ == "__main__":
    main()
