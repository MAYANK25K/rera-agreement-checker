"""Tests the check that runs inside the browser, and the folder of files that the browser loads.

pytest runs it. The Python here is the one of the laptop; web/demo/checker.test.js runs the same
check in the Python of the browser and compares the results.
"""

import hashlib
import json
import zipfile

import pytest

from app import in_browser, read_agreement
from app.check_file import answer
from evals import demo_checker
from evals.check_labels import read_rows
from evals.demo_page import EXAMPLES


def test_the_browser_gets_the_same_clauses_with_their_sources_and_hears_each_page():
    data, heard = (EXAMPLES / "made" / "example-3-missing.pdf").read_bytes(), []
    before = read_agreement.flat_page
    found = json.loads(in_browser.check(data, lambda page, pages: heard.append((page, pages))))
    clauses = answer(data, 200)["clauses"]
    assert [row | {"doc_title": "", "doc_link": ""} for row in found["clauses"]] == [
        row | {"doc_title": "", "doc_link": ""} for row in clauses
    ]
    assert all(row["doc_link"].startswith("https://") for row in found["clauses"])
    assert heard == [(n, found["pages"]) for n in range(1, found["pages"] + 1)]
    assert read_agreement.flat_page is before


def test_each_example_on_the_page_gets_the_labels_of_its_answer_key():
    key = {}
    for row in read_rows(EXAMPLES / "made.csv"):
        key.setdefault(row["agreement"], {})[row["clause"]] = row["label"]
    page = (demo_checker.ROOT / "web" / "demo" / "index.html").read_text(encoding="utf-8")
    assert len(key) == 3
    for name, labels in key.items():
        clauses = answer((EXAMPLES / "made" / f"{name}.pdf").read_bytes(), 200)["clauses"]
        assert {row["clause"]: row["label"] for row in clauses} == labels, name
        assert f'value="{name}"' in page


def test_a_bad_file_gives_the_kind_of_problem():
    found = json.loads(in_browser.check(b"%PDF-1.7 nothing", lambda *_: None))
    assert found == {"pages": 0, "error": "cannot open"}


def test_the_code_for_the_browser_is_only_code_rules_and_official_texts(tmp_path):
    demo_checker.pack_code(tmp_path / "code.zip")
    names = zipfile.ZipFile(tmp_path / "code.zip").namelist()
    assert {"app/in_browser.py", "data/protected.csv", "data/text/act-2016.txt"} <= set(names)
    assert all(name == "httpx.py" or name.startswith(("app/", "data/")) for name in names)
    assert {name.rsplit(".", 1)[1] for name in names} == {"py", "txt", "csv"}


def test_a_changed_download_stops_the_build(tmp_path, monkeypatch):
    monkeypatch.setattr(demo_checker, "KEPT", tmp_path)
    (tmp_path / "a.whl").write_bytes(b"good")
    good = hashlib.sha256(b"good").hexdigest()
    assert demo_checker.fetch("https://example.org/a.whl", good) == b"good"
    with pytest.raises(SystemExit, match="a.whl"):
        demo_checker.fetch("https://example.org/a.whl", "0" * 64)


def test_the_browser_has_the_same_pdf_library_as_the_laptop():
    lock = (demo_checker.ROOT / "uv.lock").read_text(encoding="utf-8")
    version = demo_checker.PDF_READER[0].rsplit("/", 1)[1].split("-")[1]
    assert f'name = "pypdfium2"\nversion = "{version}"' in lock
