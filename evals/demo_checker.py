"""Makes the folder web/dist-demo/python/, with which the online page checks a PDF in the browser.

evals/demo_page.py calls build(). The folder holds Pyodide (Python for browsers, MPL-2.0), the PDF
library pypdfium2 in its browser version, and our own code as a zip. Both downloads are fixed by
version and hash and kept in web/downloads/, so the visitor's browser loads nothing from other sites.
"""

import hashlib
import io
import tarfile
import zipfile
from pathlib import Path

import httpx

ROOT = Path(__file__).parent.parent
KEPT = ROOT / "web" / "downloads"
PYTHON = (
    "https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz",
    "9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb",
)
PYTHON_FILES = [
    "pyodide.mjs",
    "pyodide.asm.mjs",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
]
# The same version as in uv.lock, so the browser reads a PDF like the app does.
WHEELS = "https://files.pythonhosted.org/packages/1d/a4/8a0ccd459e52e9544ecda1c889ef2c92df4ad027"
PDF_READER = (
    f"{WHEELS}bbfbd33f055d0e299b48/pypdfium2-5.16.0-py3-none-pyemscripten_2026_0_wasm32.whl",
    "e330a6681cb0720e765df376dd734e5840e29d84af826cfae19384c089e68fa6",
)
OUR_FILES = ["app/*.py", "app/prompts/*.txt", "data/*.py", "data/*.csv", "data/text/*.txt"]


def fetch(link, sha256):
    """The bytes of a download. A file that is not the one we tested stops the build."""
    file = KEPT / link.rsplit("/", 1)[1]
    if not file.exists():
        KEPT.mkdir(parents=True, exist_ok=True)
        reply = httpx.get(link, timeout=120, follow_redirects=True)
        file.write_bytes(reply.raise_for_status().content)
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"{file} is not the file that we tested. Delete it and try again.")
    return data


def pack_code(file):
    """httpx only talks to the models, which the browser does not have, so an empty file is enough."""
    with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED) as packed:
        packed.writestr("httpx.py", "# Not used in the browser.\n")
        for pattern in OUR_FILES:
            for path in sorted(ROOT.glob(pattern)):
                packed.write(path, path.relative_to(ROOT).as_posix())


def build(folder):
    folder.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(fetch(*PYTHON))) as packed:
        for name in PYTHON_FILES:
            (folder / name).write_bytes(packed.extractfile(f"package/{name}").read())
    (folder / "pypdfium2.whl").write_bytes(fetch(*PDF_READER))
    pack_code(folder / "code.zip")
