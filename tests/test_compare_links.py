"""Tests for the search that follows links: which places linked pieces get, and the longer list.

pytest runs it. Small made-up lists, no model and no saved result.
"""

from evals.compare_links import linked, longer_pool, with_links

ORDER = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
# Piece 1 names a section of pieces 20 and 9, piece 2 names piece 3, piece 30 names piece 4.
OUT, BACK = {1: [[20, 9]], 2: [[3]]}, {4: [30]}


def test_linked_pieces_take_the_places_seven_and_eight():
    # 9 was found by search too, so it goes before 20 of the same section.
    assert with_links(ORDER, OUT, BACK, both=False)[:8] == [1, 2, 3, 4, 5, 6, 9, 7]
    assert with_links(ORDER, OUT, BACK, both=True)[:8] == [1, 2, 3, 4, 5, 6, 9, 30]


def test_without_links_the_order_stays_as_it_is():
    assert with_links(ORDER, {}, {}, both=True) == ORDER


def test_a_piece_that_is_already_in_front_is_not_added_again():
    assert linked(ORDER[:6], ORDER, OUT, BACK, both=False) == [9]


def test_the_longer_list_holds_every_linked_piece_once():
    assert longer_pool(ORDER, OUT, BACK) == [*ORDER, 20, 30]
