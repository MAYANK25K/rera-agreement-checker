"""Small helpers for PDFs with turned or cut pages, struck words and freely placed words.

evals/fresh_files.py and evals/fresh_honest.py use them. They build on evals/small_pdf.py. A page
fact is a part of the page object, such as /Rotate 90 or /CropBox[...].
"""

import re

from fpdf import FPDF

from evals.make_agreements import apply_edit
from evals.make_drawn import text_of
from evals.small_pdf import all_objects, escape, text_pages

BASE = "made-01"  # every clause is fine in it


def build(pages, page_facts=None, extra=(), resources=""):
    """page_facts is {page index: facts}. A /MediaBox there replaces the usual one."""
    objects = all_objects(pages, list(extra), resources, "", "")
    for i, facts in (page_facts or {}).items():
        n = 100 + 2 * (i % len(pages))
        if "/MediaBox" in facts:
            objects[n] = objects[n].replace("/MediaBox[0 0 595 842]", "")
        objects[n] = objects[n][:-2] + facts + ">>"
    out, table = b"%PDF-1.7\n", b"xref\n0 1\n0000000000 65535 f \n"
    for n, body in sorted(objects.items()):
        table += f"{n} 1\n{len(out):010d} 00000 n \n".encode()
        out += f"{n} 0 obj\n{body}\nendobj\n".encode("latin-1")
    end = f"trailer<</Root 1 0 R/Size {max(objects) + 1}>>\nstartxref\n{len(out)}\n%%EOF"
    return out + table + end.encode()


def edited(base, *edits, end=""):
    text = text_of(base)
    for old, new in edits:
        text = apply_edit(text, {"old": old, "new": new})
    return text + ("\n" + end if end else "")


def plain_pdf(base, *edits, end=""):
    return build(text_pages(edited(base, *edits, end=end)))


def word(x, y, text, size=10):
    return f"BT /F1 {size} Tf {x} {y} Td ({escape(text)}) Tj ET\n"


def width(s):
    p = FPDF(unit="pt")
    p.set_font("Helvetica", size=10)
    return round(p.get_string_width(s), 2)


def find_line(pages, start):
    """Page and height of the line that starts with these words, as evals/small_pdf.py draws them."""
    for i, page in enumerate(pages):
        for n, line in enumerate(re.findall(r"\((.*?)(?<!\\)\) Tj T\*", page)):
            if line.startswith(start):
                return i, 800 - 14 * n, line
    raise ValueError(start)
