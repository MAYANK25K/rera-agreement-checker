"""Tests the Ragas runner without Ragas: settings that keep data at home, inputs, and failed scores.

pytest runs it with stand-in metrics, so the "ragas" dependency group is not needed here.
"""

import math
import os

from evals import ragas_run as rr
from evals import ragas_setup as rs

ROW = {
    "question": "Q?",
    "answer": "A.",
    "facts": "F1 ; F2",
    "contexts": ["clause one", "clause two"],
}


def test_every_outside_channel_is_off_once_the_file_is_imported():
    for name, value in rs.QUIET.items():
        assert os.environ[name] == value
    assert os.environ["RAGAS_DO_NOT_TRACK"] == "true"


def test_each_metric_gets_the_inputs_it_asks_for():
    assert rr.inputs("faithfulness", ROW) == {
        "user_input": "Q?",
        "response": "A.",
        "retrieved_contexts": ["clause one", "clause two"],
    }
    assert rr.inputs("factual_correctness", ROW) == {"response": "A.", "reference": "F1 ; F2"}
    assert set(rr.inputs("context_recall", ROW)) == {
        "user_input",
        "retrieved_contexts",
        "reference",
    }


class Result:
    def __init__(self, value):
        self.value = value


class Metric:
    def __init__(self, value=None, error=None):
        self.value, self.error = value, error

    def score(self, **_):
        if self.error:
            raise self.error
        return Result(self.value)


def test_a_score_is_kept_and_a_failed_or_empty_one_is_kept_apart():
    assert rr.score_one(Metric(0.5), "faithfulness", ROW) == {"value": 0.5, "error": None}
    failed = rr.score_one(Metric(error=ValueError("bad json")), "faithfulness", ROW)
    assert failed == {"value": None, "error": "ValueError"}
    assert rr.score_one(Metric(math.nan), "faithfulness", ROW) == {"value": None, "error": "nan"}


def test_the_sample_takes_the_same_rows_from_every_group_each_time():
    rows = {f"q-{n}": {"group": g} for n, g in enumerate("aaaaabbbbbcc")}
    first = rr.sample(rows, 2, seed=8)
    assert first == rr.sample(rows, 2, seed=8)
    assert sorted(rows[i]["group"] for i in first) == ["a", "a", "b", "b", "c", "c"]


def test_the_sample_mode_saves_its_seed_and_ids_in_the_results():
    state = {"rows": {f"q-{n}": {"group": g} for n, g in enumerate("aabb")}}
    chosen = rr.chosen_ids(state, {}, None, "sample")
    assert state["sample"]["ids"] == chosen and state["sample"]["seed"] == rr.SEED
    assert len(chosen) == 4


def test_rows_are_the_marked_answers_with_the_text_of_the_pieces_they_got():
    saved = {
        "rows": [
            {
                "id": "q-1",
                "group": "g",
                "question": "Q",
                "answer": "A",
                "texts": [{"id": 7}, {"id": 3}],
            },
            {"id": "q-2", "group": "g", "question": "Q", "answer": "A", "texts": [{"id": 3}]},
        ]
    }
    pieces = {3: {"text": "three"}, 7: {"text": "seven"}}
    rows = rr.ragas_rows(saved, {"q-1"}, {"q-1": "F", "q-2": "F"}, pieces)
    assert list(rows) == ["q-1"]
    assert rows["q-1"]["contexts"] == ["seven", "three"] and rows["q-1"]["facts"] == "F"
