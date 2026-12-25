"""SQLite persistence for chat users and messages."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from server.auth import PasswordHash, hash_password, verify_password

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "database" / "chat.db"


@dataclass(frozen=True)
class UserRecord:
    username: str
    salt: bytes
    password_hash: bytes
    iterations: int
    created_at: str


@dataclass(frozen=True)
class MessageRecord:
    id: int
    room: str
    username: str
    body: str
    created_at: str


class ChatRepository:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    salt BLOB NOT NULL,
                    password_hash BLOB NOT NULL,
                    iterations INTEGER NOT NULL CHECK(iterations > 0),
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    room TEXT NOT NULL,
                    username TEXT NOT NULL,
                    body TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(username) REFERENCES users(username)
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_room_id ON messages(room, id)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at)"
            )
            conn.commit()

    def create_user(self, username: str, password: str) -> UserRecord:
        password_data: PasswordHash = hash_password(password)
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (username, salt, password_hash, iterations, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    username,
                    password_data.salt,
                    password_data.password_hash,
                    password_data.iterations,
                    created_at,
                ),
            )
            conn.commit()
        return UserRecord(
            username=username,
            salt=password_data.salt,
            password_hash=password_data.password_hash,
            iterations=password_data.iterations,
            created_at=created_at,
        )

    def get_user(self, username: str) -> Optional[UserRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT username, salt, password_hash, iterations, created_at FROM users WHERE username = ?",
                (username,),
            ).fetchone()
        if row is None:
            return None
        return UserRecord(
            username=str(row["username"]),
            salt=bytes(row["salt"]),
            password_hash=bytes(row["password_hash"]),
            iterations=int(row["iterations"]),
            created_at=str(row["created_at"]),
        )

    def authenticate_user(self, username: str, password: str) -> bool:
        user = self.get_user(username)
        if user is None:
            return False
        return verify_password(password, user.salt, user.password_hash, user.iterations)

    def save_message(self, room: str, username: str, body: str) -> MessageRecord:
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO messages (room, username, body, created_at) VALUES (?, ?, ?, ?)",
                (room, username, body, created_at),
            )
            conn.commit()
            row_id = int(cur.lastrowid)
            row = conn.execute(
                "SELECT id, room, username, body, created_at FROM messages WHERE id = ?",
                (row_id,),
            ).fetchone()
        if row is None:
            raise sqlite3.DatabaseError("Message was saved but could not be read back.")
        return self._row_to_message(row)

    def get_recent_messages(self, room: str, limit: int = 50) -> list[MessageRecord]:
        safe_limit = max(1, min(int(limit), 200))
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, room, username, body, created_at
                FROM messages
                WHERE room = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (room, safe_limit),
            ).fetchall()
        # Return chronological order for display.
        return [self._row_to_message(row) for row in reversed(rows)]

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> MessageRecord:
        return MessageRecord(
            id=int(row["id"]),
            room=str(row["room"]),
            username=str(row["username"]),
            body=str(row["body"]),
            created_at=str(row["created_at"]),
        )
