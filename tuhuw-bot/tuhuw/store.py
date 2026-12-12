"""SQLite storage for tasks. One small table, plain SQL."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime

from .parser import BANGKOK, ParsedTask

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    title         TEXT    NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
    subject       TEXT    NOT NULL,
    due_at        TEXT    NOT NULL,              -- ISO 8601 with +07:00
    priority      TEXT    NOT NULL CHECK (priority IN ('high', 'medium', 'low')),
    done_at       TEXT,                          -- NULL while open
    reminded_24h  INTEGER NOT NULL DEFAULT 0,
    reminded_2h   INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS tasks_open_by_due ON tasks (user_id, done_at, due_at);

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class Task:
    id: int
    user_id: int
    title: str
    subject: str
    due: datetime
    priority: str
    done: bool
    reminded_24h: bool
    reminded_2h: bool


def _row_to_task(row: sqlite3.Row) -> Task:
    return Task(
        id=row["id"], user_id=row["user_id"], title=row["title"], subject=row["subject"],
        due=datetime.fromisoformat(row["due_at"]).astimezone(BANGKOK), priority=row["priority"],
        done=row["done_at"] is not None, reminded_24h=bool(row["reminded_24h"]),
        reminded_2h=bool(row["reminded_2h"]),
    )


class Store:
    def __init__(self, path: str = ":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def add(self, user_id: int, task: ParsedTask, now: datetime | None = None) -> Task:
        now = now or datetime.now(BANGKOK)
        cur = self.conn.execute(
            "INSERT INTO tasks (user_id, title, subject, due_at, priority, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, task.title, task.subject, task.due.isoformat(), task.priority, now.isoformat()),
        )
        self.conn.commit()
        return self.get(user_id, cur.lastrowid)

    def get(self, user_id: int, task_id: int) -> Task | None:
        row = self.conn.execute(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
        ).fetchone()
        return _row_to_task(row) if row else None

    def open_tasks(self, user_id: int, subject: str | None = None) -> list[Task]:
        sql = "SELECT * FROM tasks WHERE user_id = ? AND done_at IS NULL"
        args: list = [user_id]
        if subject:
            sql += " AND lower(subject) = lower(?)"
            args.append(subject)
        rows = self.conn.execute(sql + " ORDER BY due_at, id", args).fetchall()
        return [_row_to_task(r) for r in rows]

    def all_open(self) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE done_at IS NULL ORDER BY due_at, id"
        ).fetchall()
        return [_row_to_task(r) for r in rows]

    def set_done(self, user_id: int, task_id: int, done: bool = True,
                 now: datetime | None = None) -> Task | None:
        """Mark done (or undo). Only the owner's own task; returns None if not found."""
        now = now or datetime.now(BANGKOK)
        cur = self.conn.execute(
            "UPDATE tasks SET done_at = ? WHERE id = ? AND user_id = ?",
            (now.isoformat() if done else None, task_id, user_id),
        )
        self.conn.commit()
        return self.get(user_id, task_id) if cur.rowcount else None

    def delete(self, user_id: int, task_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
        self.conn.commit()
        return cur.rowcount == 1

    def mark_reminded(self, task_id: int, kind: str) -> None:
        column = {"24h": "reminded_24h", "2h": "reminded_2h"}[kind]  # never user text in SQL
        self.conn.execute(f"UPDATE tasks SET {column} = 1 WHERE id = ?", (task_id,))
        if kind == "2h":  # a 2-hour ping also covers the 24-hour one
            self.conn.execute("UPDATE tasks SET reminded_24h = 1 WHERE id = ?", (task_id,))
        self.conn.commit()

    def get_meta(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
        self.conn.commit()
