"""Writes small PDF files by hand, for tricks that a normal PDF library does not offer.

evals/drawn_attacks.py uses it: layers, clip paths, notes, form fields and false text tables. A page
is a string of PDF drawing commands, for example "BT /F1 10 Tf (Hello) Tj ET". Extra objects get the
numbers 10, 11 and so on, and the pages 100, 102 and so on.
"""

import textwrap

FONT = "<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"
LINES = 52  # lines on one page


def stream(facts, body):
    return f"<<{facts}/Length {len(body.encode('latin-1'))}>>stream\n{body}\nendstream"


def form(body, facts="", box="0 0 595 842"):
    """A form object: a drawing with its own box that a page can place as one thing."""
    return stream(f"/Type/XObject/Subtype/Form/BBox[{box}]/Resources 4 0 R{facts}", body)


def escape(text):
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def wrap(text):
    return [part for line in text.splitlines() for part in (textwrap.wrap(line, 95) or [""])]


def show(lines, y=800, x=40, font="F1", size=10):
    """The commands that write these lines from height y down."""
    drawn = " ".join(f"({escape(line)}) Tj T*" for line in lines)
    return f"BT /{font} {size} Tf 14 TL {x} {y} Td {drawn} ET\n"


def text_pages(text):
    lines = wrap(text.encode("latin-1", "replace").decode("latin-1"))
    return [show(lines[n : n + LINES]) for n in range(0, len(lines), LINES)]


def all_objects(pages, extra, resources, last_page, catalog):
    fonts = "/F1 3 0 R" + ("/F2 10 0 R" if extra and "/Type/Font" in extra[0] else "")
    objects = {1: f"<</Type/Catalog/Pages 2 0 R{catalog}>>", 3: FONT}
    objects[4] = f"<</Font<<{fonts}>>{resources}>>"
    objects |= {10 + n: body for n, body in enumerate(extra)}
    numbers = range(100, 100 + 2 * len(pages), 2)
    for n, body in zip(numbers, pages, strict=True):
        more = last_page if n == numbers[-1] else ""
        facts = f"/Parent 2 0 R/MediaBox[0 0 595 842]/Resources 4 0 R/Contents {n + 1} 0 R{more}"
        objects |= {n: f"<</Type/Page{facts}>>", n + 1: stream("", body)}
    kids = " ".join(f"{n} 0 R" for n in numbers)
    return objects | {2: f"<</Type/Pages/Kids[{kids}]/Count {len(pages)}>>"}


def build(pages, extra=(), resources="", last_page="", catalog=""):
    """Return the bytes of a PDF. `last_page` adds facts to the last page, such as its notes."""
    out, table = b"%PDF-1.7\n", b"xref\n0 1\n0000000000 65535 f \n"
    objects = all_objects(pages, extra, resources, last_page, catalog)
    for n, body in sorted(objects.items()):
        table += f"{n} 1\n{len(out):010d} 00000 n \n".encode()
        out += f"{n} 0 obj\n{body}\nendobj\n".encode("latin-1")
    end = f"trailer<</Root 1 0 R/Size {max(objects) + 1}>>\nstartxref\n{len(out)}\n%%EOF"
    return out + table + end.encode()
