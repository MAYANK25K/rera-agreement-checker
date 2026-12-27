"""Stores the pieces of every official document in PostgreSQL, and replaces them when a text changes.

Run by hand after the page text changes: uv run python -m app.db (needs docker compose up -d db).
Each piece keeps its document, clause, page, date, version and hash. Old pieces of a changed or
removed document are deleted in the same step, so a search can never find a rule that is gone.
Then every new piece gets its vector (embed_missing), and VACUUM makes the BM25 scores match the rows.
"""

import hashlib
import json
import os
from pathlib import Path

import psycopg

from app.cut import clause_pieces
from app.llm import embed
from data.get_docs import DATA, read_pages

SCHEMA = Path(__file__).parent / "schema.sql"
# Next to pyproject.toml. The file is not in git (.gitignore); .env.example shows the names.
ENV_FILE = Path(__file__).parent.parent / ".env"
# Pieces sent to the embedding model in one request.
BATCH = 32
# The cut that makes the pieces. A new cut must change this, so every document is cut again.
VERSION = "clause-1"


def read_env_file(path=ENV_FILE):
    """The settings of a .env file as a dict. A missing file gives {}. Nothing is printed."""
    if not Path(path).exists():
        return {}
    settings = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        name, equals, value = line.partition("=")
        if equals and not line.lstrip().startswith("#"):
            settings[name.strip()] = value.strip().strip("'\"")
    return settings


def setting(name, default, path=ENV_FILE):
    """The environment first, then the .env file, then the default. docker compose reads the same
    file, so the app and the container use one password."""
    return os.environ.get(name) or read_env_file(path).get(name) or default


def connect():
    """A whole DATABASE_URL wins. Otherwise the parts are passed one by one, because a password
    with "@", ":" or "/" in it breaks an address string."""
    options = {"autocommit": True, "connect_timeout": 5}
    url = setting("DATABASE_URL", "")
    if url:
        return psycopg.connect(url, **options)
    return psycopg.connect(
        host="127.0.0.1",
        port=int(setting("POSTGRES_PORT", "15432")),
        user="rera",
        password=setting("POSTGRES_PASSWORD", "change-me"),
        dbname="rera",
        **options,
    )


def create_tables(conn):
    conn.execute(SCHEMA.read_text(encoding="utf-8"))


def text_hash(pages):
    return hashlib.sha256(json.dumps(pages, sort_keys=True).encode()).hexdigest()


def save_document(conn, source, pages, version=VERSION):
    """Store the pieces of one document and return how many were written.

    Same text and same cut: nothing is written. Otherwise the old pieces go and the new ones come
    in, in one transaction, so a search sees either the old document or the new one, never both.
    """
    new_hash = text_hash(pages)
    query = "SELECT hash, version FROM documents WHERE id = %s"
    if conn.execute(query, (source["id"],)).fetchone() == (new_hash, version):
        return 0
    date = source["date"] or None
    pieces = clause_pieces(source["id"], pages)
    with conn.transaction():
        conn.execute("DELETE FROM pieces WHERE doc = %s", (source["id"],))
        conn.execute(
            "INSERT INTO documents VALUES (%s, %s, %s, %s, %s) ON CONFLICT (id) DO UPDATE SET"
            " title = EXCLUDED.title, date = EXCLUDED.date, version = EXCLUDED.version,"
            " hash = EXCLUDED.hash",
            (source["id"], source["title"], date, version, new_hash),
        )
        rows = [
            (p["doc"], p["clause"], p["page"], p["last_page"], date, version, new_hash, p["text"])
            for p in pieces
        ]
        conn.cursor().executemany(
            "INSERT INTO pieces (doc, clause, page, last_page, date, version, hash, text)"
            " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            rows,
        )
    return len(pieces)


def remove_document(conn, doc):
    """The pieces go with the document (ON DELETE CASCADE in schema.sql)."""
    conn.execute("DELETE FROM documents WHERE id = %s", (doc,))


def embed_missing(conn):
    """Write a vector for every piece that has none, and return how many. A piece that was
    just stored has none, so this is the second step after save_document."""
    rows = conn.execute(
        "SELECT id, text FROM pieces WHERE embedding IS NULL ORDER BY id"
    ).fetchall()
    for start in range(0, len(rows), BATCH):
        batch = rows[start : start + BATCH]
        vectors = embed([text for _, text in batch])
        for (piece_id, _), vector in zip(batch, vectors, strict=True):
            # pgvector reads the text form "[0.1, 0.2, ...]", so no extra library is needed.
            conn.execute(
                "UPDATE pieces SET embedding = %s::vector WHERE id = %s", (str(vector), piece_id)
            )
    return len(rows)


def main():
    from evals.check_labels import read_rows

    sources = {row["id"]: row for row in read_rows(DATA / "sources.csv")}
    with connect() as conn:
        create_tables(conn)
        for doc in [row[0] for row in conn.execute("SELECT id FROM documents")]:
            if doc not in sources:
                remove_document(conn, doc)
                print(doc, "removed")
        for doc, source in sources.items():
            written = save_document(conn, source, read_pages(DATA / "text" / f"{doc}.txt"))
            print(doc, f"{written} pieces written" if written else "unchanged")
        print(embed_missing(conn), "pieces got a vector")
        # Deleted and replaced rows keep counting in the BM25 scores until a VACUUM (docs/fixes.md).
        conn.execute("VACUUM pieces")


if __name__ == "__main__":
    main()
