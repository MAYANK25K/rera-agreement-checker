"""Reads a PDF into clean text with page numbers, and marks pages that need a person to check.

app/cut.py calls clean() before it cuts the official documents. read_pdf() is for new PDFs and
uploaded agreements: Docling won our comparison of readers (docs/decisions.md, phase 3). It is an
extra package group, so the GitHub check does not install it: uv sync --group read
"""

import re
from collections import Counter

# Docling grades every page. Below "good" the text may be wrong, so a person must look at it.
UNSURE = {"poor", "fair"}
# Header and footer lines sit at the top or the bottom of a page.
EDGE = 2


def shape(line):
    """The same header on page 14 and page 16 differs only in its page number."""
    return re.sub(r"\d+", "#", line.strip())


def is_broken_font(line):
    """Old Marathi fonts without a proper font table come out as Latin-1 letters such as É and ¨.
    A line with two English words stays, because a bad clause between such letters must be read."""
    if len(re.findall(r"[A-Za-z]{4,}", line)) >= 2:
        return False
    letters = [c for c in line if not c.isspace()]
    odd = sum("À" <= c <= "ÿ" or c in "¦¨" for c in letters)
    return bool(letters) and odd / len(letters) > 0.2


def edge_lines(text):
    lines = text.splitlines()
    return set(lines[:EDGE] + lines[-EDGE:])


def header_shapes(pages):
    """A header is an edge line whose shape is on at least a third of the pages, so a document
    needs a few pages before anything counts as a header."""
    seen = Counter(shape(line) for text in pages.values() for line in edge_lines(text))
    return {line for line, times in seen.items() if times >= max(3, len(pages) / 3)}


def headers(pages):
    """The header and footer lines of each page as one text, the same text only once. app/check.py
    reads them apart, because a clause can stand there, and one page can have another number in it.
    Lines without words, such as "Page 7", are left out, or every page would be new."""
    shapes, found = header_shapes(pages), {}
    for text in pages.values():
        lines = [line for line in text.splitlines() if shape(line) in shapes]
        lines = [line for line in lines if re.search(r"(?!page)[a-z]{4,}", line, re.IGNORECASE)]
        found["\n".join(lines)] = True
    return [text for text in found if text]


def clean(pages):
    """Drop page headers and footers, and lines in a broken font. Nothing else changes."""
    shapes = header_shapes(pages)
    cleaned = {}
    for n, text in pages.items():
        edges = edge_lines(text)
        keep = [
            line
            for line in text.splitlines()
            if not is_broken_font(line) and not (line in edges and shape(line) in shapes)
        ]
        cleaned[n] = "\n".join(keep)
    return cleaned


def please_check(grade):
    return grade in UNSURE


def converter(lang="en"):
    """Docling with text recognition for pages that are images or have a broken text layer."""
    from docling.datamodel import pipeline_options as p
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, PdfFormatOption

    # The ONNX backend, because the PyTorch weights of RapidOCR fail torch's safe loading.
    ocr = p.RapidOcrOptions(lang=[lang], backend="onnxruntime", replace_broken_text_layer=True)
    option = PdfFormatOption(pipeline_options=p.PdfPipelineOptions(ocr_options=ocr))
    return DocumentConverter(format_options={InputFormat.PDF: option})


def read_pdf(file):
    """Return {page: {"text": ..., "please_check": ...}} for every page of a PDF."""
    result = converter().convert(file)
    pages = {}
    for n in result.document.pages:
        text = result.document.export_to_markdown(page_no=n)
        grade = result.confidence.pages[n].mean_grade.value
        pages[n] = {"text": text, "please_check": please_check(grade)}
    return pages
