"""Tests that pieces are stored with their facts and that old pieces go when a document changes.

They need the database (docker compose up -d db). Without it they are skipped, except on GitHub,
where NEED_DB is set and a missing database is a failure.
"""

import os

import psycopg
import pytest

from app import db

SOURCE = {"id": "test-order", "title": "Test order", "date": "2026-01-02"}
OLD = {1: "1. The promoter shall refund within forty-five days.\n2. Old second rule."}
NEW = {1: "1. The promoter shall refund within thirty days.\n2. New second rule."}


@pytest.fixture
def conn():
    try:
        conn = db.connect()
    except psycopg.OperationalError:
        if os.environ.get("NEED_DB"):
            raise
        pytest.skip("the database is not running")
    db.create_tables(conn)
    db.remove_document(conn, SOURCE["id"])
    yield conn
    db.remove_document(conn, SOURCE["id"])
    conn.close()


def stored(conn):
    query = "SELECT clause, page, date::text, version, hash, text FROM pieces WHERE doc = %s"
    return conn.execute(query + " ORDER BY id", (SOURCE["id"],)).fetchall()


def test_each_piece_keeps_document_clause_page_date_version_and_hash(conn):
    assert db.save_document(conn, SOURCE, OLD) == 2
    clause, page, date, version, text_hash, text = stored(conn)[0]
    assert (clause, page, date, version) == ("1", 1, "2026-01-02", db.VERSION)
    assert text_hash == db.text_hash(OLD)
    assert text.startswith("1. The promoter")


def test_the_same_text_again_changes_nothing(conn):
    db.save_document(conn, SOURCE, OLD)
    before = stored(conn)
    assert db.save_document(conn, SOURCE, OLD) == 0
    assert stored(conn) == before


def test_a_changed_document_leaves_no_old_piece(conn):
    db.save_document(conn, SOURCE, OLD)
    db.save_document(conn, SOURCE, NEW)
    texts = [row[-1] for row in stored(conn)]
    assert texts == ["1. The promoter shall refund within thirty days.", "2. New second rule."]
    assert {row[4] for row in stored(conn)} == {db.text_hash(NEW)}


def test_a_removed_document_takes_its_pieces_along(conn):
    db.save_document(conn, SOURCE, OLD)
    db.remove_document(conn, SOURCE["id"])
    assert stored(conn) == []
