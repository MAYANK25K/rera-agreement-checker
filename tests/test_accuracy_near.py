"""Tests the glue that gives a found piece its neighbours, so a cut sentence is whole again.

pytest runs it with made-up pieces. No server and no database are needed.
"""

from evals.accuracy_near import with_neighbours


def piece(n, doc="act-2016"):
    return {"id": n, "doc": doc, "page": n, "last_page": n, "clause": str(n), "text": f"part {n}"}


PIECES = {n: piece(n) for n in range(1, 7)} | {7: piece(7, "order-1"), 8: piece(8, "order-1")}


def test_a_piece_comes_with_the_one_before_and_after_it():
    (found,) = with_neighbours([3], PIECES)
    assert (found["id"], found["text"]) == (3, "part 2\npart 3\npart 4")
    assert (found["page"], found["last_page"]) == (2, 4)


def test_pieces_that_touch_become_one_text_at_the_best_place():
    found = with_neighbours([8, 5, 3], PIECES)
    assert [f["id"] for f in found] == [8, 5]
    assert found[1]["text"] == "part 2\npart 3\npart 4\npart 5\npart 6"


def test_a_neighbour_never_comes_from_another_document():
    (found,) = with_neighbours([7], PIECES)
    assert found["text"] == "part 7\npart 8"
    assert with_neighbours([6], PIECES)[0]["text"] == "part 5\npart 6"


def test_the_saved_pieces_do_not_change():
    with_neighbours([3], PIECES)
    assert PIECES[3] == piece(3)
