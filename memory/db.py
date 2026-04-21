"""SQLite layer for Arena's long-term memory."""
from __future__ import annotations
import sqlite3
import json
import time
from pathlib import Path
from typing import Any, Iterable

DEFAULT_DB_PATH = Path.home() / ".arena" / "memory.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   REAL    NOT NULL,
    title        TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role            TEXT    NOT NULL CHECK (role IN ('system','user','assistant')),
    content         TEXT    NOT NULL,
    created_at      REAL    NOT NULL,
    lang            TEXT
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, id);

CREATE TABLE IF NOT EXISTS preferences (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS facts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    topic      TEXT NOT NULL,
    content    TEXT NOT NULL,
    created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_facts_topic ON facts(topic);
"""


class MemoryDB:
    """Thin SQLite wrapper. Safe for single-process CLI use."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ---- conversations ----
    def new_conversation(self, title: str | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO conversations (started_at, title) VALUES (?, ?)",
            (time.time(), title),
        )
        self.conn.commit()
        return cur.lastrowid

    def latest_conversation_id(self) -> int | None:
        row = self.conn.execute(
            "SELECT id FROM conversations ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return row["id"] if row else None

    # ---- messages ----
    def add_message(self, conv_id: int, role: str, content: str, lang: str | None = None) -> int:
        cur = self.conn.execute(
            "INSERT INTO messages (conversation_id, role, content, created_at, lang) VALUES (?,?,?,?,?)",
            (conv_id, role, content, time.time(), lang),
        )
        self.conn.commit()
        return cur.lastrowid

    def recent_messages(self, conv_id: int, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT role, content, lang, created_at FROM messages "
            "WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
            (conv_id, limit),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def search_messages(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT conversation_id, role, content, created_at FROM messages "
            "WHERE content LIKE ? ORDER BY id DESC LIMIT ?",
            (f"%{query}%", limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # ---- preferences ----
    def set_pref(self, key: str, value: Any) -> None:
        self.conn.execute(
            "INSERT INTO preferences (key, value, updated_at) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, json.dumps(value), time.time()),
        )
        self.conn.commit()

    def get_pref(self, key: str, default: Any = None) -> Any:
        row = self.conn.execute(
            "SELECT value FROM preferences WHERE key = ?", (key,)
        ).fetchone()
        return json.loads(row["value"]) if row else default

    def all_prefs(self) -> dict[str, Any]:
        rows = self.conn.execute("SELECT key, value FROM preferences").fetchall()
        return {r["key"]: json.loads(r["value"]) for r in rows}

    def delete_pref(self, key: str) -> None:
        self.conn.execute("DELETE FROM preferences WHERE key = ?", (key,))
        self.conn.commit()

    # ---- facts ----
    def add_fact(self, topic: str, content: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO facts (topic, content, created_at) VALUES (?,?,?)",
            (topic, content, time.time()),
        )
        self.conn.commit()
        return cur.lastrowid

    def find_facts(self, topic: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
        if topic:
            rows = self.conn.execute(
                "SELECT * FROM facts WHERE topic LIKE ? ORDER BY id DESC LIMIT ?",
                (f"%{topic}%", limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM facts ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.conn.close()
