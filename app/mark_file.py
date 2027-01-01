"""Finds the place of each clause in one uploaded PDF, in its own Python process.

app/main.py calls mark_file() after the check, because the model can change a result at the end. A
PDF that crashes the PDF library ends only that process. The results and the PDF go in through its
input and the places come out of its output, so nothing touches the disk or the list of processes.
"""

import json
import subprocess
import sys

import pypdfium2

from app.check_file import ROOT
from app.marks import mark


def mark_file(data, rows, most_seconds):
    """Return the size of each page and the marks of each clause."""
    command = [sys.executable, "-m", "app.mark_file"]
    sent = json.dumps(rows).encode() + b"\n" + data
    done = subprocess.run(
        command, input=sent, capture_output=True, timeout=most_seconds, cwd=ROOT, check=True
    )
    return json.loads(done.stdout)


def answer(rows, data):
    with pypdfium2.PdfDocument(data) as pdf:
        sizes = [pdf.get_page_size(n) for n in range(len(pdf))]
        return {"sizes": sizes, "marks": mark(pdf, rows)}


if __name__ == "__main__":
    print(json.dumps(answer(json.loads(sys.stdin.buffer.readline()), sys.stdin.buffer.read())))
