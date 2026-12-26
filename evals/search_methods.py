"""The search ways that only the comparison needs: ts_rank, an HNSW index and the bge-m3 model.

evals/compare_search.py calls it. The app keeps only what won (app/search.py). These stay here so
that a later phase can run the comparison again, and so the app has no code that nothing uses.
"""

import re
import time
from contextlib import contextmanager

from app.cut import with_context
from app.db import create_tables, embed_missing
from app.llm import embed
from app.search import COLUMNS, POOL, embed_pieces, find, top_k

BGE = "bge-m3"


def ts_query(question):
    """The words of the question joined with OR, so one shared word is enough, as with BM25.
    to_tsquery drops stop words and cuts the rest to stems."""
    return " | ".join(re.findall(r"[A-Za-z0-9]+", question))


def ts_rank_search(conn, question, docs, k=POOL):
    """Normal PostgreSQL text search, ordered by ts_rank (word counts, no length or rarity weight)."""
    sql = (
        f"SELECT {COLUMNS}, ts_rank(to_tsvector('english', text), q) AS score"
        " FROM pieces, to_tsquery('english', %(q)s) AS q"
        " WHERE doc = ANY(%(docs)s) AND to_tsvector('english', text) @@ q"
        " ORDER BY score DESC, id LIMIT %(k)s"
    )
    return find(conn, sql, {"q": ts_query(question), "docs": docs, "k": k})


@contextmanager
def hnsw_index(conn):
    """An HNSW index for the length of the block, then it is dropped again. It gives the build
    time. enable_seqscan is off, or the planner would ignore the index on a table this small."""
    start = time.perf_counter()
    conn.execute("CREATE INDEX pieces_hnsw ON pieces USING hnsw (embedding vector_cosine_ops)")
    build_seconds = time.perf_counter() - start
    conn.execute("SET enable_seqscan = off")
    try:
        yield build_seconds
    finally:
        conn.execute("RESET enable_seqscan")
        conn.execute("DROP INDEX pieces_hnsw")


@contextmanager
def stopword_index(conn):
    """Swaps the BM25 index of schema.sql for one that also drops English stop words ("the", "is"),
    and puts the original back at the end (create_tables makes it again)."""
    conn.execute("DROP INDEX pieces_words")
    conn.execute(
        "CREATE INDEX pieces_words_stop ON pieces USING paradedb"
        " (id, (text::pdb.simple('stemmer=english', 'stopwords_language=english')))"
    )
    try:
        yield
    finally:
        conn.execute("DROP INDEX pieces_words_stop")
        create_tables(conn)


@contextmanager
def context_pieces(conn):
    """For the length of the block, every piece starts with one line (document, clause, page; the
    line of app.cut.with_context that phase 3 measured), and its vector is made again. The
    transaction is rolled back at the end, so the stored pieces are exactly as before."""
    sql = "SELECT p.id, d.title, d.date, p.clause, p.page, p.text FROM pieces p JOIN documents d ON d.id = p.doc"
    try:
        with conn.transaction(force_rollback=True):
            for piece_id, title, date, clause, page, text in conn.execute(sql).fetchall():
                piece = {"clause": clause, "page": page, "text": text}
                line = with_context(piece, f"{title} ({date})" if date else title)
                conn.execute(
                    "UPDATE pieces SET text = %s, embedding = NULL WHERE id = %s", (line, piece_id)
                )
            embed_missing(conn)
            yield
    finally:
        # The rolled-back rows would still change the BM25 scores until a VACUUM (docs/fixes.md).
        conn.execute("VACUUM pieces")


def meaning_everywhere(conn, vector, k=POOL):
    """Meaning search over all pieces with no document filter. With a filter the planner chose
    the plain index on `doc` and ignored the HNSW index, so the two could not be compared."""
    sql = (
        f"SELECT {COLUMNS}, 1 - (embedding <=> %(v)s::vector) AS score FROM pieces"
        " ORDER BY embedding <=> %(v)s::vector LIMIT %(k)s"
    )
    return find(conn, sql, {"v": str(vector), "k": k})


def uses_index(conn, vector):
    """True when the planner runs meaning_everywhere through the HNSW index."""
    sql = "EXPLAIN SELECT id FROM pieces ORDER BY embedding <=> %s::vector LIMIT 40"
    return any("pieces_hnsw" in row[0] for row in conn.execute(sql, (str(vector),)))


def bge_search(conn, docs, questions):
    """Meaning search with bge-m3 in plain Python. It needs no instruction line before a question."""
    pieces = find(conn, f"SELECT {COLUMNS} FROM pieces WHERE doc = ANY(%s) ORDER BY id", (docs,))
    vectors = embed_pieces(pieces, BGE)
    asked = dict(zip(questions, embed(questions, BGE), strict=True))
    return lambda question: [pieces[n] for n in top_k(asked[question], vectors, POOL)]
