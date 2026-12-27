"""Checks one uploaded PDF by code in its own Python process, so it can be stopped after a time.

app/main.py calls check_file(). The same file also runs as that process: it reads the PDF from its
input and writes the result to its output, so nothing touches the disk. A PDF that crashes the PDF
library then ends only this process. The page texts go back too, because the model reads later.
"""

import json
import subprocess
import sys
from pathlib import Path

import pypdfium2

from app.check import check_pages
from app.hidden_text import seen_pages
from app.read_pdf import clean
from data.get_docs import pdf_pages

ROOT = Path(__file__).parent.parent


def check_file(data, most_pages, most_seconds):
    """Return pages, texts, seen texts and clauses, or an error. Raises TimeoutExpired after most_seconds."""
    command = [sys.executable, "-m", "app.check_file", str(most_pages)]
    done = subprocess.run(
        command, input=data, capture_output=True, timeout=most_seconds, cwd=ROOT, check=True
    )
    found = json.loads(done.stdout)
    for name in ("texts", "seen"):
        if found.get(name):  # JSON turns the page numbers into words
            found[name] = {int(n): text for n, text in found[name].items()}
    return found


def answer(data, most_pages):
    """An error is passed on by its kind only, because its message can hold the text."""
    pages = 0
    try:
        with pypdfium2.PdfDocument(data) as pdf:
            pages = len(pdf)
        if pages > most_pages:
            return {"pages": pages, "error": "too many pages"}
        texts = pdf_pages(data)
        if not any(text.strip() for text in clean(texts).values()):
            return {"pages": pages, "error": "no text"}
        seen = seen_pages(data)
        found = check_pages(texts, seen=seen)
        return {"pages": pages, "texts": texts, "seen": seen, "clauses": found}
    except pypdfium2.PdfiumError:
        return {"pages": pages, "error": "cannot open"}
    except Exception as error:  # noqa: BLE001 - any kind of error can hold the text
        return {"pages": pages, "error": type(error).__name__}


if __name__ == "__main__":
    print(json.dumps(answer(sys.stdin.buffer.read(), int(sys.argv[1]))))
