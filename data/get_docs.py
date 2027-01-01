"""Downloads the documents of a list and writes the text of their pages.

Run by hand: uv run python -m data.get_docs [list.csv] [--text]. The PDFs go into docs/ next to
the list and stay out of Git, because the official page is the real source. The text of the pages
in data/text/ is in Git, because every label quote is checked against it.
"""

import argparse
import csv
import hashlib
import re
from pathlib import Path

import httpx
import pypdfium2

DATA = Path(__file__).parent
# The fourth letter of a tax number (PAN) is P for a person. Firms have another letter.
PERSONAL = {
    "tax number of a person": r"\b[A-Z]{3}P[A-Z]\s?\d{4}\s?[A-Z]\b",
    "Aadhaar number": r"\b\d{4}[ -]\d{4}[ -]\d{4}\b",
    "mobile number": r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{4} ?\d{5}(?!\d)",
}


def page_list(text):
    """Turn "1,3,6-8" into [1, 3, 6, 7, 8]."""
    pages = []
    for part in text.split(","):
        first, _, last = part.partition("-")
        pages += range(int(first), int(last or first) + 1)
    return pages


def check_hash(doc_id, content, expected):
    """Stop when a document is not the one we read, because our quotes may no longer be in it."""
    found = hashlib.sha256(content).hexdigest()
    if not expected:
        print(f"{doc_id}: no hash in the list yet, it is {found}")
    elif found != expected:
        raise SystemExit(f"{doc_id} has changed at its source. Read it again before using it.")


def download(row, folder):
    """Return the path of the PDF. Fetch it only when it is not there."""
    file = folder / f"{row['id']}.pdf"
    if not file.exists():
        # The official site refuses clients that do not look like a browser.
        headers = {"User-Agent": "Mozilla/5.0"}
        reply = httpx.get(row["link"], headers=headers, follow_redirects=True, timeout=120)
        reply.raise_for_status()
        file.write_bytes(reply.content)
    check_hash(row["id"], file.read_bytes(), row["sha256"])
    return file


def pdf_pages(file):
    """Return the text of each page, counted from 1."""
    with pypdfium2.PdfDocument(file) as pdf:
        pages = {n: page.get_textpage().get_text_range() for n, page in enumerate(pdf, 1)}
    return {n: fix_hyphens(text) for n, text in pages.items()}


def personal_data(pages):
    """Return the page and the kind of each personal number, never the number itself."""
    return [
        f"page {n}: {kind}"
        for n, text in pages.items()
        for kind, find in PERSONAL.items()
        if re.search(find, text)
    ]


def fix_hyphens(text):
    """The PDF library writes the mark U+FFFE for a hyphen at the end of a line."""
    return text.replace("\ufffe", "-")


def read_pages(file):
    """Read a text file whose pages start with a line such as "=== page 3 ==="."""
    parts = re.split(r"^=== page (\d+) ===\n", file.read_text(encoding="utf-8"), flags=re.MULTILINE)
    return {int(n): text.strip() for n, text in zip(parts[1::2], parts[2::2], strict=True)}


def write_pages(file, pages):
    text = "\n".join(f"=== page {n} ===\n{body.strip()}" for n, body in pages.items())
    file.write_text("\n".join(line.rstrip() for line in text.splitlines()) + "\n", encoding="utf-8")


def merge_pages(wanted, from_pdf, typed):
    """Scans have no text or a bad one, so the text written down from its picture wins."""
    return {n: typed.get(n) or from_pdf[n] for n in wanted}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("list", nargs="?", type=Path, default=DATA / "sources.csv")
    parser.add_argument("--text", action="store_true", help="also write data/text/")
    args = parser.parse_args()
    folder = args.list.parent / "docs"
    folder.mkdir(exist_ok=True)
    with args.list.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        pdf = download(row, folder)
        # Only the lists of agreements have the column "use". Official papers name officers.
        if row.get("use") and (found := personal_data(pdf_pages(pdf))):
            raise SystemExit(f"{row['id']} must not be used, it has personal data: {found}")
        if args.text:
            typed_file = DATA / "typed" / f"{row['id']}.txt"
            typed = read_pages(typed_file) if typed_file.exists() else {}
            pages = merge_pages(page_list(row["pages"]), pdf_pages(pdf), typed)
            write_pages(DATA / "text" / f"{row['id']}.txt", pages)
    print(f"{len(rows)} documents are ready in {folder}")


if __name__ == "__main__":
    main()
