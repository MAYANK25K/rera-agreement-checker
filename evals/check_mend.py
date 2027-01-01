"""Runs every attack, every honest file and all agreements by code alone, and names what changed.

Run by hand: uv run python -m evals.check_mend NAME [BEFORE]. It writes phase-11-mend-NAME.json and
compares with phase-11-mend-BEFORE.json. It calls the check itself and not the web API. Reading a PDF
is slow, so its result is kept in the temp folder until the code that reads it changes.
"""

import hashlib
import json
import pickle
import sys
import tempfile
from pathlib import Path

from app.check import check_pages
from app.read_agreement import read_agreement
from evals import fresh_files, fresh_honest, make_drawn
from evals.check_agreements import FOLDER, SETS, about_run
from evals.check_attacks import judge
from evals.check_labels import read_rows
from evals.make_attacks import CASES, FILES, MADE
from evals.run import EVALS

READERS = [
    "app/hidden_text.py",
    "app/unread_words.py",
    "app/read_agreement.py",
    "app/changed_ink.py",
]
CACHE = Path(tempfile.gettempdir()) / "agreement-reads"
CODE = b"".join((EVALS.parent / name).read_bytes() for name in READERS)


def read(data):
    """read_agreement(), or the saved result for the same file and the same code."""
    CACHE.mkdir(exist_ok=True)
    file = CACHE / hashlib.sha256(CODE + data).hexdigest()
    if not file.exists():
        file.write_bytes(pickle.dumps(read_agreement(data)))
    return pickle.loads(file.read_bytes())


def labels(data):
    found = read(data)
    rows = check_pages(found["texts"], seen=found["seen"], unread_words=found["unread"])
    return {row["clause"]: row["label"] for row in rows}


def attack_groups():
    groups = json.loads(CASES.read_text(encoding="utf-8"))
    for case in groups["attack"] + groups["normal"]:
        case["data"] = (FILES / f"{case['name']}.pdf").read_bytes()
    groups |= {"drawn": make_drawn.attacks(), "drawn_normal": make_drawn.normal()}
    return groups | {"fresh": fresh_files.attacks(), "fresh_honest": fresh_honest.honest()}


def score_group(cases, clean):
    out = {"wrong": {}, "worst": []}
    for case in cases:
        found = judge(case, clean[case["base"]], 200, labels(case["data"]))
        if found["worst"]:
            out["worst"].append(case["name"])
        if found["changed"]:
            out["wrong"][case["name"]] = found["changed"]
    return out | {"files": len(cases)}


def score_agreements(folder, key):
    rows = [row for row in read_rows(FOLDER / key) if row["sure"] == "yes"]
    ours = {n: labels((folder / f"{n}.pdf").read_bytes()) for n in {r["agreement"] for r in rows}}
    wrong, worst = {}, []
    for row in rows:
        name, label = f"{row['agreement']} {row['clause']}", ours[row["agreement"]][row["clause"]]
        if label != row["label"]:
            wrong[name] = f"{row['label']} -> {label}"
            worst += [name] if label == "matches" and row["label"] in ("differs", "missing") else []
    return {"wrong": wrong, "worst": worst, "files": len(rows)}


def say_change(before, now):
    for group, found in now.items():
        old = before.get(group, {"wrong": {}, "worst": []})
        print(
            f"{group}: {found['files']}, worst {len(old['worst'])} -> {len(found['worst'])},",
            end=" ",
        )
        print(f"wrong {len(old['wrong'])} -> {len(found['wrong'])}")
        for kind in ("worst", "wrong"):
            print("   gone:", sorted(set(old[kind]) - set(found[kind])), kind)
            print("   new:", {n for n in found[kind] if n not in old[kind]} or "none", kind)


def main(name, before=None):
    groups = attack_groups()
    bases = {case["base"] for cases in groups.values() for case in cases}
    clean = {base: labels((MADE / f"{base}.pdf").read_bytes()) for base in bases}
    now = {group: score_group(cases, clean) for group, cases in groups.items()}
    now |= {group: score_agreements(FOLDER / folder, key) for group, folder, key in SETS}
    file = EVALS / "results" / "phase-11-mend-{}.json"
    result = json.dumps(about_run(None) | {"groups": now}, indent=1, ensure_ascii=False)
    Path(str(file).format(name)).write_text(result + "\n", encoding="utf-8")
    old = json.loads(Path(str(file).format(before)).read_text("utf-8"))["groups"] if before else {}
    say_change(old, now)


if __name__ == "__main__":
    main(*sys.argv[1:])
