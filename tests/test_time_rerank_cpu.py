"""Tests the timing of the reranker on the processor with a made scorer and a made clock.

evals/time_rerank_cpu.py is the file under test. No model is loaded and no database is needed.
"""

import json

from evals import time_rerank_cpu as timing


def run(monkeypatch, tmp_path, seconds_each, questions=5):
    now = [0.0]

    def scorer(question, texts):
        now[0] += seconds_each
        return [1.0] * len(texts)

    monkeypatch.setattr(timing, "OUT", tmp_path / "out.json")
    monkeypatch.setattr(timing, "clock", lambda: now[0])
    jobs = [(f"q-{n}", "Who pays?", [{"id": 1, "text": "The promoter."}]) for n in range(questions)]
    timing.measure(jobs, scorer)
    return json.loads((tmp_path / "out.json").read_text(encoding="utf-8"))


def test_a_fast_model_passes_the_rule(monkeypatch, tmp_path):
    result = run(monkeypatch, tmp_path, 4)
    assert (result["median"], result["slowest"], result["fast_enough"]) == (4, 4, True)
    assert len(result["rows"]) == 5


def test_a_slow_model_stops_early_and_what_it_did_is_saved(monkeypatch, tmp_path):
    result = run(monkeypatch, tmp_path, 400)
    assert len(result["rows"]) == 2
    assert result["fast_enough"] is False


def test_one_question_is_not_enough_to_say_fast(monkeypatch, tmp_path):
    assert run(monkeypatch, tmp_path, 1, questions=1)["fast_enough"] is None
