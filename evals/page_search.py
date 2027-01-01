"""Searches pictures of the pages: the question against page images, with no text reading at all.

Run by hand: uv run --group rerank --with "sentence-transformers[image]" --with peft python -m
evals.page_search PDFS [DEVICE] [SMALL]. PDFS is the folder of data/get_docs.py, SMALL a number of pages.
The scores are saved after every page in phase-10-pages.json; evals/compare_pages.py counts them.
"""

import sys
import time
from pathlib import Path

from app.ask import searched_documents
from data.get_docs import DATA, read_pages
from evals.check_labels import read_rows
from evals.compare_rerank import RESULTS, write_json
from evals.late_search import first_pieces
from evals.run import EVALS

# 250M weights, MIT, English, about 1 GB: https://huggingface.co/ModernVBERT/colmodernvbert
MODEL = "ModernVBERT/colmodernvbert"
# 72 points are one inch, so this is 100 dots per inch. The model makes the picture smaller itself.
SCALE = 100 / 72
MOST = 50


def pages(small=None):
    """Every page that search uses: the same documents and page numbers as the page texts."""
    texts = [(d, read_pages(DATA / "text" / f"{d}.txt")) for d in searched_documents()]
    return [[doc, page] for doc, numbers in texts for page in numbers][:small]


def picture(folder, doc, page):
    import pypdfium2

    pdf = pypdfium2.PdfDocument(Path(folder) / f"{doc}.pdf")
    image = pdf[page - 1].render(scale=SCALE).to_pil()
    pdf.close()
    return image


def main(folder, device="cpu", small=None):
    from sentence_transformers import MultiVectorEncoder

    model, wanted = MultiVectorEncoder(MODEL, device=device), pages(small and int(small))
    questions, start, scores = read_rows(EVALS / "questions.csv"), time.time(), []
    asked = model.encode_query([r["question"] for r in questions])
    path = RESULTS / f"phase-10-pages{'-small' if small else ''}.json"
    for doc, page in wanted:
        seen = model.encode_document([picture(folder, doc, page)])
        # One column per page. The page vectors are not kept, so the memory stays small.
        scores.append(model.similarity(asked, seen)[:, 0].tolist())
        done = wanted[: len(scores)]
        rows = [
            {"id": r["id"], "found": first_pieces([s[n] for s in scores], done, MOST)}
            for n, r in enumerate(questions)
        ]
        seconds = round((time.time() - start) / len(done), 2)
        write_json(
            path,
            {"model": MODEL, "device": device, "seconds_per_page": seconds}
            | {"pages": len(done), "of": len(wanted), "rows": rows},
        )
        print(doc, page, seconds, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
