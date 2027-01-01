"""Tests what the container needs: the address of the database and the models, and the rules.

pytest runs it. No Docker, no database and no model is used: the files are read as text, and the
database is a fake. The real start is tried by hand (docs/run.md).
"""

import re
import sys
from contextlib import nullcontext
from pathlib import Path

from app import db

COMPOSE = Path("compose.yaml").read_text(encoding="utf-8")


def test_the_database_host_can_be_set(monkeypatch):
    seen = {}
    monkeypatch.setattr(db.psycopg, "connect", lambda **options: seen.update(options))
    monkeypatch.setattr(db, "read_env_file", lambda path=None: {})  # not the real .env
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_HOST", "db")
    db.connect()
    assert seen["host"] == "db"


def test_the_image_holds_all_that_its_code_imports():
    # The image has app/ and data/, but not evals/ (Dockerfile).
    files = [*Path("app").glob("*.py"), *Path("data").glob("*.py")]
    found = [
        f.name
        for f in files
        if re.search(r"^\s*(from|import) evals", f.read_text("utf-8"), re.MULTILINE)
    ]
    assert found == []


class Nothing:
    """A database without any document, which takes every statement."""

    def execute(self, *_):
        return []


def test_the_rules_are_stored_without_the_folder_evals(monkeypatch):
    stored = []
    monkeypatch.setitem(sys.modules, "evals.check_labels", None)
    monkeypatch.setattr(db, "connect", lambda: nullcontext(Nothing()))
    monkeypatch.setattr(db, "save_document", lambda conn, source, pages: stored.append(source))
    monkeypatch.setattr(db, "embed_missing", lambda conn: 0)
    db.main()
    assert len(stored) == 17 and all(source["title"] for source in stored)


def test_compose_gives_the_database_and_the_models_to_the_app():
    for line in ("POSTGRES_HOST: db", 'POSTGRES_PORT: "5432"', "host.docker.internal:host-gateway"):
        assert line in COMPOSE
    for name in ("LLM_URL", "EMBED_URL", "RERANK_URL"):
        # 127.0.0.1 in .env is the computer itself, but inside a container it is the container.
        address = re.search(rf"^ +{name}: \${{DOCKER_{name}:-(.+)}}$", COMPOSE, re.MULTILINE)[1]
        assert address.startswith("http://host.docker.internal:")
