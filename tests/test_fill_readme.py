"""Checks that the numbers in the README and in docs/scores.md are the numbers in the result files.

pytest runs it, so a changed result file with an old document fails before the merge.
"""

from evals import fill_readme, readme_tables
from evals.phase_2_tables import hit_at_5, limit_line


def test_readme_has_todays_numbers():
    text = fill_readme.README.read_text(encoding="utf-8")
    assert readme_tables.TOP_START in text and fill_readme.CHECK_START in text
    assert fill_readme.fill_top(text) == text


def test_the_score_page_has_todays_numbers():
    text = fill_readme.SCORES.read_text(encoding="utf-8")
    assert fill_readme.fill(text) == text


def test_the_second_hidden_run_is_used_only_when_it_is_judged():
    files = {"phase-8-hidden.json": {"judged": 55, "right": "32/55"}}
    assert readme_tables.newest_hidden(files.get)[1] == "first use"
    files["phase-12-hidden.json"] = {"judged": 0}
    assert readme_tables.newest_hidden(files.get)[1] == "first use"
    files["phase-12-hidden.json"] = {"judged": 55}
    assert readme_tables.newest_hidden(files.get)[1] == "second and last use"


def test_a_hit_needs_one_right_piece_and_questions_without_one_are_left_out():
    rows = [
        {"found": [1, 2], "right": [2, 9]},
        {"found": [1, 2], "right": [7]},
        {"found": [1, 2], "right": []},
    ]
    assert hit_at_5(rows) == "1/2"


def row(id, group, gated, passed):
    return {"id": id, "group": group, "gated": gated, "verdict": {"pass": passed}}


def test_the_limit_line_counts_only_stopped_questions_that_the_documents_answer():
    outside = "not in the documents"
    c = [
        row("a", "hinglish", True, False),
        row("b", outside, True, True),
        row("c", "hinglish", False, True),
    ]
    b = [
        row("a", "hinglish", False, True),
        row("b", outside, False, True),
        row("c", "hinglish", False, True),
    ]
    line = limit_line(c, b)
    assert "stopped 2 questions: 1 that the documents cannot answer" in line
    assert "Of those 1, C has 0 right and B has 1" in line


def test_only_the_marked_part_is_replaced():
    text = f"top\n{fill_readme.START}\nyesterday\n{fill_readme.END}\nbottom"
    filled = fill_readme.fill(text)
    assert filled.startswith("top\n") and filled.endswith("\nbottom") and "yesterday" not in filled
