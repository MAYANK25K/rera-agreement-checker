"""Tests for the texts that reach the model in phase 6: the first 8, and the old-rule marks.

The marks lost on the judged answers (fix 30), so the app prompt has none. Only the phase 6
test in evals/run_e.py still adds them, so that the test can be repeated.
"""

from app import answer
from app.replaced import with_notes
from evals.run_e import NOTED_RULES, answer_file, sent_texts

FEE = {"id": 99, "doc": "rules-2017", "page": 94}
FEE["text"] = (
    "subject to a minimum of rupees fifty thousand only and a maximum of rupees ten lakhs;"
)
MONTH = {"id": 98, "doc": "order-38-2022", "page": 5}
MONTH["text"] = (
    "(excluding basements and podiums) within one month from the date of issue of occupancy certificate."
)


def pieces(n):
    return [{"id": i, "doc": "act-2016", "page": 1, "text": f"piece {i}"} for i in range(n)]


def test_only_the_first_eight_pieces_go():
    assert [p["id"] for p in sent_texts(pieces(12))] == list(range(8))


def test_the_app_prompt_has_no_old_rule_marks():
    system = answer.messages("What is the fee?", [FEE, MONTH])[0]["content"]
    assert answer.VERSION == "answer-1"
    assert "fifty thousand only and a maximum" in system
    assert "[replaced" not in system and "NOTE" not in system


def test_the_phase_6_test_still_swaps_and_notes():
    system = answer.messages("When?", with_notes([FEE, MONTH]), NOTED_RULES)[0]["content"]
    assert "fifty thousand only and a maximum" not in system
    assert "[replaced from 2019-06-06" in system
    assert "NOTE, WRONG TODAY" in system


def test_the_answer_file_gets_a_new_name_with_a_tag():
    assert answer_file("baseline").name == "phase-6-answers-baseline.json"
    assert answer_file("baseline", "swap").name == "phase-6-answers-baseline-swap.json"
