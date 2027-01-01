"""Tests for reading database settings from the .env file. The files here are made in a temp folder."""

import re
from pathlib import Path

from app import db, settings


def test_lines_become_settings_and_comments_blank_lines_and_quotes_are_handled(tmp_path):
    path = tmp_path / ".env"
    path.write_text(
        "# a comment\n\nPOSTGRES_PORT=15432\nPOSTGRES_PASSWORD='a=b c'\nOTHER=\"x\"\nno equals sign\n",
        encoding="utf-8",
    )
    assert db.read_env_file(path) == {
        "POSTGRES_PORT": "15432",
        "POSTGRES_PASSWORD": "a=b c",
        "OTHER": "x",
    }


def test_a_password_with_url_characters_reaches_the_database_driver_unchanged(monkeypatch):
    # A password such as "p@ss:w/rd" broke the old address "postgresql://user:password@host"
    # (the driver took part of the password for the host name). Keyword arguments have no such limit.
    seen = {}
    monkeypatch.setattr(db.psycopg, "connect", lambda *args, **kwargs: seen.update(kwargs))
    monkeypatch.setattr(db, "read_env_file", lambda path=None: {})  # not the real .env
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss:w/rd#1")
    db.connect()
    assert seen["password"] == "p@ss:w/rd#1"
    assert seen["host"] == "127.0.0.1"


def test_a_database_url_in_the_environment_is_used_whole(monkeypatch):
    seen = []
    monkeypatch.setattr(db.psycopg, "connect", lambda *args, **kwargs: seen.append(args))
    monkeypatch.setattr(db, "read_env_file", lambda path=None: {})
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db.example:5432/x")
    db.connect()
    assert seen == [("postgresql://u:p@db.example:5432/x",)]


def test_a_missing_file_gives_no_settings(tmp_path):
    assert db.read_env_file(tmp_path / "nothing") == {}


def test_the_environment_wins_over_the_file_and_the_file_wins_over_the_default(
    tmp_path, monkeypatch
):
    path = tmp_path / ".env"
    path.write_text("POSTGRES_PASSWORD=from-file\nPOSTGRES_PORT=1111\n", encoding="utf-8")
    monkeypatch.setenv("POSTGRES_PORT", "2222")
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    monkeypatch.delenv("NOT_SET_ANYWHERE", raising=False)
    assert db.setting("POSTGRES_PORT", "default", path) == "2222"
    assert db.setting("POSTGRES_PASSWORD", "default", path) == "from-file"
    assert db.setting("NOT_SET_ANYWHERE", "default", path) == "default"


def test_the_example_file_names_every_setting_and_no_unused_one():
    example = Path(".env.example").read_text(encoding="utf-8")
    named = set(re.findall(r"^#? ?([A-Z_]+)=", example, re.MULTILINE))
    # OLD_POSTGRES_PASSWORD is for one command only, so it is explained there (app/db_password.py).
    compose = set(re.findall(r"\$\{([A-Z_]+)", Path("compose.yaml").read_text(encoding="utf-8")))
    assert named == {*settings.NUMBERS, *settings.OTHERS} | compose
