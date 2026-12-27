"""Tests for the password change. A fake connection records the statement; nothing touches a database."""

import pytest

from app import db_password


class FakeConnection:
    def __init__(self):
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement.as_string())


def test_the_statement_sets_the_new_password_and_quotes_it_safely():
    conn = FakeConnection()
    db_password.change_password(conn, "it's@a:b/c")
    # The quote inside the password is doubled, so it cannot end the string early.
    assert conn.statements == ["ALTER USER rera PASSWORD 'it''s@a:b/c'"]


def test_the_placeholder_password_is_refused_because_it_would_change_nothing():
    conn = FakeConnection()
    with pytest.raises(ValueError):
        db_password.change_password(conn, "change-me")
    assert conn.statements == []


def test_an_empty_password_is_refused():
    with pytest.raises(ValueError):
        db_password.change_password(FakeConnection(), "")
