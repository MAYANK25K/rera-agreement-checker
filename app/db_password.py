"""Changes the password of the database user to the one in .env, without printing it.

Run once by hand: uv run python -m app.db_password. PostgreSQL reads POSTGRES_PASSWORD only when its
data volume is first made, so writing a new password into .env does not change a database that
already exists. This connects with the old password (default "change-me", or OLD_POSTGRES_PASSWORD),
sets the new one, and prints only "password changed". The new password is never shown.
"""

import os
import sys

import psycopg
from psycopg import sql

from app.db import setting

PLACEHOLDER = "change-me"


def change_password(conn, new):
    if not new or new == PLACEHOLDER:
        raise ValueError("put your own POSTGRES_PASSWORD into .env first")
    # ALTER USER cannot take a bound value, so the value is quoted as a literal by the driver.
    conn.execute(sql.SQL("ALTER USER rera PASSWORD {}").format(sql.Literal(new)))


def main():
    old = os.environ.get("OLD_POSTGRES_PASSWORD", PLACEHOLDER)
    host, port = setting("POSTGRES_HOST", "127.0.0.1"), int(setting("POSTGRES_PORT", "15432"))
    with psycopg.connect(
        host=host, port=port, user="rera", password=old, dbname="rera", autocommit=True
    ) as conn:
        change_password(conn, setting("POSTGRES_PASSWORD", ""))
    print("password changed")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, psycopg.Error) as error:
        # The message of a driver error can name the user and host, but not the password.
        sys.exit(f"not changed: {type(error).__name__}")
