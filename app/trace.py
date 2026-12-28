"""Writes one log line for each step of a request, all with the id that the user sees.

app/main.py calls it after a check. Such a list of steps is called a trace. It shows where the time
went and what the model did. It never holds text: the replies of the model quote the agreement, so
only their size, time and use go into the log.
"""

FACTS = ("clause", "part", "seconds", "prompt_tokens", "completion_tokens")


def use_of(step):
    """What became of one reply of the model."""
    if step["reply"] is None:
        return "no-reply"
    return "refused" if step["problem"] else "used"


def trace(log, request_id, read, steps):
    """`read` has the facts of reading the PDF, `steps` the replies of the model."""
    lines = [{"step": "read"} | read]
    for step in steps:
        facts = {name: step[name] for name in FACTS if name in step}
        lines.append({"step": "model"} | facts | {"result": use_of(step)})
    for line in lines:
        text = " ".join(f"{name}={str(value).replace(' ', '-')}" for name, value in line.items())
        log.info("trace id=%s %s", request_id, text)
