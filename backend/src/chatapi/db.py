"""Conversation history behind one small interface, on SQLite or Postgres.

The app depends on the ``ChatStore`` protocol, never on a specific database. ``SQLiteStore`` is the
zero-setup default the unit tests run on; ``PostgresStore`` speaks the same methods over psycopg and
is exercised by the CI integration job against a real Postgres service. ``make_store`` picks one from
the database URL.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Protocol

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS users (
        id {pk},
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        token TEXT UNIQUE NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS conversations (
        id {pk},
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS messages (
        id {pk},
        conversation_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        seq INTEGER NOT NULL
    )
    """,
)


class DuplicateUserError(Exception):
    """Raised when a username is already taken."""


@dataclass(frozen=True, slots=True)
class User:
    id: int
    username: str
    token: str


@dataclass(frozen=True, slots=True)
class Message:
    role: str
    content: str


class ChatStore(Protocol):
    def init_schema(self) -> None: ...
    def create_user(self, username: str, password_hash: str, token: str) -> User: ...
    def auth_record(self, username: str) -> tuple[User, str] | None: ...
    def user_by_token(self, token: str) -> User | None: ...
    def create_conversation(self, user_id: int, title: str) -> int: ...
    def conversation_owner(self, conversation_id: int) -> int | None: ...
    def add_message(self, conversation_id: int, role: str, content: str) -> None: ...
    def messages(self, conversation_id: int) -> list[Message]: ...


class SQLiteStore:
    def __init__(self, path: str) -> None:
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        for stmt in _SCHEMA:
            self._conn.execute(stmt.format(pk="INTEGER PRIMARY KEY AUTOINCREMENT"))
        self._conn.commit()

    def create_user(self, username: str, password_hash: str, token: str) -> User:
        try:
            cur = self._conn.execute(
                "INSERT INTO users (username, password_hash, token) VALUES (?, ?, ?)",
                (username, password_hash, token),
            )
            self._conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DuplicateUserError(username) from exc
        return User(id=int(cur.lastrowid or 0), username=username, token=token)

    def auth_record(self, username: str) -> tuple[User, str] | None:
        row = self._conn.execute(
            "SELECT id, username, token, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        if row is None:
            return None
        return User(row["id"], row["username"], row["token"]), row["password_hash"]

    def user_by_token(self, token: str) -> User | None:
        row = self._conn.execute("SELECT id, username, token FROM users WHERE token = ?", (token,)).fetchone()
        return User(row["id"], row["username"], row["token"]) if row else None

    def create_conversation(self, user_id: int, title: str) -> int:
        cur = self._conn.execute("INSERT INTO conversations (user_id, title) VALUES (?, ?)", (user_id, title))
        self._conn.commit()
        return int(cur.lastrowid or 0)

    def conversation_owner(self, conversation_id: int) -> int | None:
        row = self._conn.execute("SELECT user_id FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        return int(row["user_id"]) if row else None

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        seq = self._conn.execute(
            "SELECT COALESCE(MAX(seq), 0) + 1 AS n FROM messages WHERE conversation_id = ?",
            (conversation_id,),
        ).fetchone()["n"]
        self._conn.execute(
            "INSERT INTO messages (conversation_id, role, content, seq) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, seq),
        )
        self._conn.commit()

    def messages(self, conversation_id: int) -> list[Message]:
        rows = self._conn.execute(
            "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY seq", (conversation_id,)
        ).fetchall()
        return [Message(r["role"], r["content"]) for r in rows]


class PostgresStore:
    """Same contract as SQLiteStore, over psycopg. Exercised by the CI Postgres integration job."""

    def __init__(self, url: str) -> None:
        import psycopg

        self._conn = psycopg.connect(url, autocommit=True)

    def init_schema(self) -> None:
        with self._conn.cursor() as cur:
            for stmt in _SCHEMA:
                cur.execute(stmt.format(pk="BIGSERIAL PRIMARY KEY"))

    def create_user(self, username: str, password_hash: str, token: str) -> User:
        import psycopg

        try:
            with self._conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash, token) VALUES (%s, %s, %s) RETURNING id",
                    (username, password_hash, token),
                )
                row = cur.fetchone()
        except psycopg.errors.UniqueViolation as exc:
            raise DuplicateUserError(username) from exc
        return User(id=int(row[0]) if row else 0, username=username, token=token)

    def auth_record(self, username: str) -> tuple[User, str] | None:
        with self._conn.cursor() as cur:
            cur.execute("SELECT id, username, token, password_hash FROM users WHERE username = %s", (username,))
            row = cur.fetchone()
        if row is None:
            return None
        return User(int(row[0]), str(row[1]), str(row[2])), str(row[3])

    def user_by_token(self, token: str) -> User | None:
        with self._conn.cursor() as cur:
            cur.execute("SELECT id, username, token FROM users WHERE token = %s", (token,))
            row = cur.fetchone()
        return User(int(row[0]), str(row[1]), str(row[2])) if row else None

    def create_conversation(self, user_id: int, title: str) -> int:
        with self._conn.cursor() as cur:
            cur.execute("INSERT INTO conversations (user_id, title) VALUES (%s, %s) RETURNING id", (user_id, title))
            row = cur.fetchone()
        return int(row[0]) if row else 0

    def conversation_owner(self, conversation_id: int) -> int | None:
        with self._conn.cursor() as cur:
            cur.execute("SELECT user_id FROM conversations WHERE id = %s", (conversation_id,))
            row = cur.fetchone()
        return int(row[0]) if row else None

    def add_message(self, conversation_id: int, role: str, content: str) -> None:
        with self._conn.cursor() as cur:
            cur.execute("SELECT COALESCE(MAX(seq), 0) + 1 FROM messages WHERE conversation_id = %s", (conversation_id,))
            row = cur.fetchone()
            seq = int(row[0]) if row else 1
            cur.execute(
                "INSERT INTO messages (conversation_id, role, content, seq) VALUES (%s, %s, %s, %s)",
                (conversation_id, role, content, seq),
            )

    def messages(self, conversation_id: int) -> list[Message]:
        with self._conn.cursor() as cur:
            cur.execute(
                "SELECT role, content FROM messages WHERE conversation_id = %s ORDER BY seq", (conversation_id,)
            )
            rows = cur.fetchall()
        return [Message(str(r[0]), str(r[1])) for r in rows]


def make_store(database_url: str) -> ChatStore:
    if database_url.startswith("sqlite:///"):
        return SQLiteStore(database_url.removeprefix("sqlite:///"))
    if database_url.startswith(("postgresql://", "postgres://")):
        return PostgresStore(database_url)
    raise ValueError(f"unsupported database url: {database_url!r}")
