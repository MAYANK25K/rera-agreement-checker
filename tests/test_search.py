"""Tests for joining two search lists, and for word and meaning search in the database.

join_lists needs nothing. The database tests need docker compose up -d db; without it they are
skipped, except on GitHub, where NEED_DB is set. They use short vectors made by hand, so no
embedding model has to run.
"""

import os

import psycopg
import pytest

from app import db
from app.search import NOT_FOUND_BELOW, join_lists, meaning_search, nothing_fits, word_search

SOURCE = {"id": "test-order", "title": "Test order", "date": "2026-01-02"}
PAGES = {
    1: "1. Order 38/2022 says the promoter shall refund the money within forty-five days.\n"
    "2. A buyer may ask for a refund of the extra money with interest.\n"
    "3. Parking spaces are listed in the agreement.",
}


def test_a_piece_high_in_both_lists_beats_a_piece_first_in_one():
    assert join_lists([["a", "b", "c"], ["b", "a", "d"]])[:2] == ["a", "b"]
    assert join_lists([["a", "b"], ["c", "b"]])[0] == "b"


def test_a_piece_in_one_list_only_is_kept():
    assert set(join_lists([["a"], ["b"]])) == {"a", "b"}


def test_a_tie_goes_to_the_piece_of_the_first_list():
    assert join_lists([["a", "b"], ["b", "a"]]) == ["a", "b"]


def test_the_same_piece_is_listed_once_and_no_list_means_no_result():
    assert join_lists([["a", "a"]]).count("a") == 1
    assert join_lists([]) == []


def test_nothing_fits_when_no_piece_comes_back_or_the_best_one_is_too_far():
    assert nothing_fits([])
    assert nothing_fits([{"score": NOT_FOUND_BELOW - 0.01}])
    assert not nothing_fits([{"score": NOT_FOUND_BELOW}])
    assert not nothing_fits([{"score": 0.8}, {"score": 0.1}])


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
    db.save_document(conn, SOURCE, PAGES)
    yield conn
    db.remove_document(conn, SOURCE["id"])
    conn.close()


def vector(place):
    """A 1024-number vector with a single 1, so two vectors are close only when places are equal."""
    return [1.0 if n == place else 0.0 for n in range(1024)]


def test_word_search_finds_a_name_and_a_number_that_meaning_may_miss(conn):
    found = word_search(conn, "What does Order 38/2022 say?", ["test-order"], 3)
    assert found[0]["text"].startswith("1. Order 38/2022")


def test_word_search_matches_other_forms_of_a_word(conn):
    found = word_search(conn, "refunded", ["test-order"], 3)
    assert {"1", "2"} <= {piece["clause"] for piece in found}


def test_word_search_only_looks_in_the_given_documents(conn):
    assert word_search(conn, "refund", ["no-such-document"], 3) == []


def test_meaning_search_puts_the_closest_vector_first_and_skips_pieces_without_one(conn):
    query = "SELECT id FROM pieces WHERE doc = 'test-order' ORDER BY id"
    ids = [row[0] for row in conn.execute(query)]
    # Only the first two pieces get a vector. The third has none and must not come back.
    for place, piece_id in enumerate(ids[:2]):
        conn.execute(
            "UPDATE pieces SET embedding = %s::vector WHERE id = %s", (str(vector(place)), piece_id)
        )
    found = meaning_search(conn, vector(1), ["test-order"], 5)
    assert [piece["id"] for piece in found] == [ids[1], ids[0]]
    assert found[0]["score"] == pytest.approx(1.0)
