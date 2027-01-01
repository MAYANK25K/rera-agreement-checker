"""Reads the settings once at the start and stops with a clear message when one is wrong.

app/upload.py calls it when the app starts. All settings are environment variables (the list is in
.env.example), and each one has a default. A message names the setting and what it must be, but
never its value, because the value can be a password.
"""

import os

# The default, the lowest and the highest value.
NUMBERS = {
    "MAX_MB": (20, 1, 100),
    "MAX_PAGES": (200, 1, 1000),
    "MAX_SECONDS": (30, 1, 600),
    "CHECKS_PER_MINUTE": (10, 1, 1000),
    "QUESTIONS_PER_MINUTE": (10, 1, 1000),
}
# app/db.py, app/llm.py and app/ask.py read these themselves and hold their defaults.
OTHERS = ["POSTGRES_HOST", "POSTGRES_PORT", "POSTGRES_PASSWORD", "DATABASE_URL", "LLM_URL"]
OTHERS += ["EMBED_URL", "RERANK_URL", "ANSWER_MODEL", "EMBED_MODEL", "FEEDBACK_FILE"]


def problem(name, value):
    """Say what is wrong with one setting, or return None."""
    if not value.strip():
        return f"{name} is empty. Give it a value or remove the line."
    if name == "POSTGRES_PORT" or name in NUMBERS:
        _, low, high = NUMBERS.get(name, (None, 1, 65535))
        if not value.isdecimal() or not low <= int(value) <= high:
            return f"{name} must be a whole number from {low} to {high}."
    if name.endswith("_URL"):
        starts = ("postgresql://",) if name == "DATABASE_URL" else ("http://", "https://")
        if not value.startswith(starts):
            return f"{name} must start with {' or '.join(starts)}."
    return None


def read_settings(env=os.environ):
    """Return the limits. Name every problem at once, so nobody has to start again and again."""
    given = {name: env[name] for name in [*NUMBERS, *OTHERS] if name in env}
    problems = [found for name, value in given.items() if (found := problem(name, value))]
    if problems:
        raise SystemExit(
            "The app did not start. Please fix these settings:\n" + "\n".join(problems)
        )
    return {name: int(given.get(name, NUMBERS[name][0])) for name in NUMBERS}
