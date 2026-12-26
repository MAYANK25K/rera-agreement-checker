"""Measures one local model: speed, memory, JSON, tool calls and ten project questions.

Run by hand: uv run python -m evals.model_bench <name> <server process id>
It needs a running llama-server on port 8080. It exists so that we choose our models by
measuring them on this laptop. It is an extra file because evals/run.py tests our app, not a model.
"""

import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

HERE = Path(__file__).parent
URL = "http://127.0.0.1:8080"
CASES = json.loads((HERE / "model_bench_cases.json").read_text(encoding="utf-8"))
LAW = (HERE / "model_bench_law.txt").read_text(encoding="utf-8")
CLAUSE = {
    "type": "object",
    "properties": {
        "topic": {
            "enum": ["defects", "carpet_area", "missed_payment", "conveyance", "association"]
        },
        "number": {"type": "number"},
        "unit": {"enum": ["days", "weeks", "months", "years", "percent"]},
    },
    "required": ["topic", "number", "unit"],
}
RULES = (
    "Answer only from the numbered texts. Answer in one or two sentences and end with the number "
    "of the text you used, like [2]. If the texts do not answer the question, reply NOT FOUND."
)


def tool(name, description, **types):
    fields = {key: {"type": kind} for key, kind in types.items()}
    schema = {"type": "object", "properties": fields, "required": list(fields)}
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": schema},
    }


TOOLS = [
    tool("search_rules", "Search the RERA rules by topic", query="string"),
    tool("open_order", "Open one MahaRERA order", number="integer", year="integer"),
    tool("compare_numbers", "Compare a found number with a limit", found="number", limit="number"),
]


def chat(messages, **extra):
    body = {"messages": messages, "temperature": 0, "max_tokens": 300, **extra}
    reply = httpx.post(f"{URL}/v1/chat/completions", json=body, timeout=600)
    reply.raise_for_status()
    return reply.json()


def json_passes(case):
    """Returns (passed, raw answer). The values must be right, not only the shape."""
    prompt = f"Read this clause and fill the fields.\n\n{case['text']}"
    form = {"type": "json_schema", "json_schema": {"name": "clause", "schema": CLAUSE}}
    answer = chat([{"role": "user", "content": prompt}], response_format=form)
    text = answer["choices"][0]["message"]["content"]
    try:
        return json.loads(text) == case["want"], text
    except json.JSONDecodeError:
        return False, text


def tool_passes(case):
    """The right tool with the right values. A search text only has to contain the topic."""
    message = chat([{"role": "user", "content": case["ask"]}], tools=TOOLS)["choices"][0]["message"]
    calls = message.get("tool_calls") or []
    if case["name"] is None or not calls:
        return case["name"] is None and not calls, str(calls)
    call = calls[0]["function"]
    args = json.loads(call["arguments"])
    if call["name"] == "search_rules" == case["name"]:
        same = case["args"]["query"] in str(args.get("query", "")).lower()
    else:
        same = args == case["args"]
    return len(calls) == 1 and call["name"] == case["name"] and same, json.dumps(call)


def question_passes(case):
    """Every needed fact must be in the answer, and the right text number must be named."""
    messages = [
        {"role": "system", "content": RULES},
        {"role": "user", "content": f"{LAW}\nQuestion: {case['ask']}"},
    ]
    answer = chat(messages)["choices"][0]["message"]["content"]
    facts = all(re.search(fact, answer, re.IGNORECASE) for fact in case["must"])
    return facts and (case["source"] is None or f"[{case['source']}]" in answer), answer


def speed():
    """Sends a new 4,000-token prompt and reads the times that the server measured."""
    text = f"Run {time.time()}\n" + LAW * 6
    tokens = httpx.post(f"{URL}/tokenize", json={"content": text}, timeout=60).json()["tokens"]
    body = {"prompt": tokens[:4000], "n_predict": 200, "ignore_eos": True, "temperature": 0}
    reply = httpx.post(f"{URL}/completion", json=body, timeout=900)
    reply.raise_for_status()
    times = reply.json()["timings"]
    first = (times["prompt_ms"] + times["predicted_per_token_ms"]) / 1000
    return {
        "prompt_tokens": times["prompt_n"],
        "tokens_per_second": round(times["predicted_per_second"], 1),
        "seconds_to_first_token": round(first, 1),
    }


def memory(pid):
    """RAM held by the server, RAM still free on the laptop, and total VRAM in use."""
    script = (
        f"[int]((Get-Process -Id {pid}).WorkingSet64/1MB);"
        "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1KB)"
    )
    ram = subprocess.run(
        ["powershell", "-NoProfile", script], check=True, capture_output=True, text=True
    )
    query = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
    gpu = subprocess.run(query, check=True, capture_output=True, text=True)
    held, free = ram.stdout.split()
    return {"server_ram_mb": int(held), "free_ram_mb": int(free), "vram_mb": int(gpu.stdout)}


def main(name, pid):
    result = {"model": name, "date": datetime.now().isoformat(timespec="seconds")}
    result["speed"] = [speed(), speed()]
    result["memory"] = memory(pid)
    checks = {"json": json_passes, "tools": tool_passes, "questions": question_passes}
    for group, check in checks.items():
        start = time.time()
        rows = [(case, *check(case)) for case in CASES[group]]
        result[group] = {
            "passed": sum(row[1] for row in rows),
            "total": len(rows),
            "seconds": round(time.time() - start, 1),
            "rows": [{"case": c, "passed": p, "answer": a} for c, p, a in rows],
        }
    path = HERE / "results" / f"model-bench-{name}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    scores = {group: f"{result[group]['passed']}/{result[group]['total']}" for group in checks}
    print(name, result["speed"], result["memory"], scores)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
