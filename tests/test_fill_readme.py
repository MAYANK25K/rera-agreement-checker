"""Checks that the numbers in the README are the numbers in the label files.

pytest runs it, so a changed label file with an old README fails before the merge.
"""

from evals import fill_readme


def test_readme_has_todays_numbers():
    text = fill_readme.README.read_text(encoding="utf-8")
    assert fill_readme.fill(text) == text


def test_a_hit_needs_one_right_piece_and_questions_without_one_are_left_out():
    rows = [
        {"found": [1, 2], "right": [2, 9]},
        {"found": [1, 2], "right": [7]},
        {"found": [1, 2], "right": []},
    ]
    assert fill_readme.hit_at_5(rows) == "1/2"


def test_only_the_marked_part_is_replaced():
    text = f"top\n{fill_readme.START}\nyesterday\n{fill_readme.END}\nbottom"
    filled = fill_readme.fill(text)
    assert filled.startswith("top\n") and filled.endswith("\nbottom") and "yesterday" not in filled
