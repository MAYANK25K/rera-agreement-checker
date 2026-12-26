"""Compares PDF readers on 10 of our pages: scans, a table, page headers and Marathi.

Run by hand, one reader at a time, then score. The readers are not project packages, so each
runs in a temporary environment and the tests never import them:
  uv run python -m evals.compare_readers read pypdfium2
  uv run --with docling==2.159.2 --with onnxruntime python -m evals.compare_readers read docling-en
  uv run --with marker-pdf==2.2.1 python -m evals.compare_readers read marker
  uv run python -m evals.compare_readers score
"""

import json
import statistics
import sys
import time
from pathlib import Path

from data.get_docs import DATA, fix_hyphens
from evals.read_scores import score_page

RESULTS = Path(__file__).parent / "results"
PAGES = [
    ("order-38-2022", 1, "scan, order number written by hand"),
    ("order-38-2022", 7, "scan, protected clauses"),
    ("order-57-2024", 4, "scan with a table"),
    ("circular-36-2021", 2, "scan with a bad hidden text layer"),
    ("order-66-2026", 1, "scan without a text layer"),
    ("act-2016", 16, "text, gazette page header"),
    ("rules-2017", 109, "text, broken Marathi page header"),
    ("rules-2019-amendment", 6, "text, Marathi header and a printer's footer"),
    ("order-60-2024", 25, "text, numbered clauses of the model agreement"),
    ("rules-2019-amendment", 1, "Marathi with a broken text layer"),
]


def pypdfium2_reader():
    import pypdfium2

    def read(file, page):
        with pypdfium2.PdfDocument(file) as pdf:
            return fix_hyphens(pdf[page - 1].get_textpage().get_text_range()), None

    return read


def docling_reader(lang):
    from docling.datamodel import pipeline_options as p
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter, PdfFormatOption

    # The ONNX backend, because RapidOCR's PyTorch weights fail the safe loading of torch 2.6+.
    ocr = p.RapidOcrOptions(lang=[lang], backend="onnxruntime", replace_broken_text_layer=True)
    option = PdfFormatOption(pipeline_options=p.PdfPipelineOptions(ocr_options=ocr))
    converter = DocumentConverter(format_options={InputFormat.PDF: option})

    def read(file, page):
        result = converter.convert(file, page_range=(page, page))
        scores = result.confidence.pages[page]
        return result.document.export_to_markdown(), [scores.mean_grade, scores.low_grade]

    return read


def marker_reader():
    from marker.config.parser import ConfigParser
    from marker.models import create_model_dict
    from marker.output import text_from_rendered

    # The same models as `marker_single --mode fast`, its own choice on a computer without CUDA.
    models = create_model_dict(load_indra=True, no_server=True)

    def read(file, page):
        settings = {"page_range": str(page - 1), "mode": "fast", "output_format": "markdown"}
        parser = ConfigParser(settings | {"disable_image_extraction": True, "disable_tqdm": True})
        converter = parser.get_converter_cls()(
            config=parser.generate_config_dict(),
            artifact_dict=models,
            processor_list=parser.get_processors(),
            renderer=parser.get_renderer(),
        )
        return text_from_rendered(converter(str(file)))[0], None

    return read


READERS = {
    "pypdfium2": pypdfium2_reader,
    "docling-en": lambda: docling_reader("en"),
    "docling-devanagari": lambda: docling_reader("devanagari"),
    "marker": marker_reader,
}


def read_all(name):
    read = READERS[name]()
    rows = []
    for doc, page, kind in PAGES:
        start = time.time()
        text, grade = read(DATA / "docs" / f"{doc}.pdf", page)
        seconds = round(time.time() - start, 1)
        rows.append({"doc": doc, "page": page, "kind": kind, "seconds": seconds, "text": text})
        rows[-1]["grade"] = [str(getattr(g, "value", g)) for g in grade] if grade else None
        print(doc, page, seconds, rows[-1]["grade"], flush=True)
    out = RESULTS / f"phase-3-read-{name}.json"
    text = json.dumps({"reader": name, "pages": rows}, indent=1, ensure_ascii=False)
    out.write_text(text + "\n", encoding="utf-8")


def score_all():
    """One table for all readers that were run: the same scores on the same pages."""
    table = {}
    for file in sorted(RESULTS.glob("phase-3-read-*.json")):
        saved = json.loads(file.read_text(encoding="utf-8"))
        pages = [r | score_page(r["doc"], r["page"], r["text"]) for r in saved["pages"]]
        table[saved["reader"]] = {"totals": totals(pages), "pages": drop_text(pages)}
    out = RESULTS / "phase-3-readers.json"
    out.write_text(json.dumps(table, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({name: t["totals"] for name, t in table.items()}, indent=1))


def totals(pages):
    def total(key):
        return sum(p.get(key, 0) for p in pages)

    typed = [p["same_as_typed"] for p in pages if "same_as_typed" in p]
    return {
        "quotes_found": f"{total('quotes_found')}/{total('quotes')}",
        "mean_same_as_typed": round(statistics.mean(typed), 3),
        "marathi_phrases_found": f"{total('marathi_found')}/{total('marathi')}",
        "noise_lines_left": total("noise_lines"),
        "median_seconds_per_page": statistics.median(p["seconds"] for p in pages),
    }


def drop_text(pages):
    return [{k: v for k, v in p.items() if k != "text"} for p in pages]


if __name__ == "__main__":
    read_all(sys.argv[2]) if sys.argv[1] == "read" else score_all()
