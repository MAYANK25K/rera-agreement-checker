"""Tests that wrong settings stop the start with a clear message that never shows a value.

pytest runs it. Every test gives its own settings, so the real ones are not read.
"""

import pytest

from app.settings import read_settings


def test_without_settings_the_defaults_are_used():
    settings = read_settings({})
    limits = {"MAX_MB": 20, "MAX_PAGES": 200, "MAX_SECONDS": 30}
    assert settings == limits | {"CHECKS_PER_MINUTE": 10, "QUESTIONS_PER_MINUTE": 10}


def test_a_setting_wins_over_the_default():
    assert read_settings({"MAX_PAGES": "50"})["MAX_PAGES"] == 50


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("MAX_PAGES", "lots"),
        ("MAX_SECONDS", "-7"),
        ("MAX_MB", "99999"),
        ("POSTGRES_PORT", "secret77"),
        ("LLM_URL", "secret-host:8080"),
        ("EMBED_URL", "[secret"),
        ("DATABASE_URL", "secret-word"),
        ("RERANK_URL", "secret-word"),
    ],
)
def test_a_wrong_setting_is_named_but_not_shown(name, value):
    with pytest.raises(SystemExit) as stop:
        read_settings({name: value})
    assert name in str(stop.value)
    assert value not in str(stop.value).replace(name, "")


def test_a_model_name_may_not_be_empty():
    # Without a name no model would ever count as ours, and nobody would see why.
    with pytest.raises(SystemExit, match="ANSWER_MODEL is empty"):
        read_settings({"ANSWER_MODEL": ""})


def test_all_problems_are_named_at_once_and_empty_means_missing():
    with pytest.raises(SystemExit) as stop:
        read_settings({"POSTGRES_PASSWORD": " ", "MAX_MB": ""})
    assert "POSTGRES_PASSWORD is empty" in str(stop.value)
    assert "MAX_MB is empty" in str(stop.value)
