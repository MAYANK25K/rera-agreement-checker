"""Tests for the four ways to cut text into pieces, and for the context line."""

from app.cut import (
    child_pieces,
    clause_pieces,
    heading_pieces,
    is_clause,
    is_heading,
    piece_starts,
    with_context,
)

ACT = {
    16: "(4) On formation of the association,\nall documents shall be handed over.\n"
    "17. (1) The promoter shall execute a registered conveyance deed\nin favour of the allottee:",
    17: "Provided that the deed shall be carried out within three months.\n"
    "(2) After obtaining the occupancy certificate the promoter shall hand over the plans.",
}


def test_clause_numbers_are_found_at_the_start_of_a_line():
    assert is_clause("17. (1) The promoter shall")
    assert is_clause("(2) After obtaining")
    assert is_clause("7.1 The Promoter shall give possession")
    assert is_clause("15A. The Allottee shall")
    assert not is_clause("(a) in accordance with the terms")
    assert not is_clause("2016 (the Act) and all sections")


def test_a_new_piece_starts_at_each_clause_and_after_too_many_letters():
    lines = ["17. (1) first", "more", "(2) second", "x" * 50, "y" * 50, "z"]
    assert piece_starts(lines, is_clause, most=60) == [0, 2, 4]


def test_clause_pieces_cross_a_page_and_keep_both_page_numbers():
    pieces = clause_pieces("act-2016", ACT)
    assert [p["clause"] for p in pieces] == ["(4)", "17(1)", "17(2)"]
    assert pieces[1]["page"] == 16 and pieces[1]["last_page"] == 17
    assert "within three months" in pieces[1]["text"]


def test_headings_are_short_lines_without_an_end_mark():
    assert is_heading("CHAPTER III")
    assert is_heading("FIRST SCHEDULE")
    assert not is_heading("allottees.")
    assert not is_heading("in favour of the allottee along with the undivided proportionate title")
    pages = {1: "CHAPTER III\nFirst rule text.\nCHAPTER IV\nSecond rule text."}
    assert [p["text"] for p in heading_pieces("act-2016", pages)] == [
        "CHAPTER III\nFirst rule text.",
        "CHAPTER IV\nSecond rule text.",
    ]


def test_child_pieces_point_to_their_full_clause():
    parents = clause_pieces("act-2016", ACT)
    children = child_pieces(parents, most=40)
    assert len(children) > len(parents)
    for child in children:
        assert child["text"] in parents[child["parent"]]["text"]


def test_the_context_line_names_the_document_clause_and_page():
    piece = clause_pieces("act-2016", ACT)[1]
    text = with_context(piece, "Real Estate Act 2016")
    assert text.splitlines()[0] == "Real Estate Act 2016, 17(1), page 16."
    assert text.endswith(piece["text"])
