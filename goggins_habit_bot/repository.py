from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

from .models import CheckinStatus, Habit, HabitCheckin, User

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    habit_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    habit_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE,
    UNIQUE (habit_id, date)
);

CREATE INDEX IF NOT EXISTS idx_habits_user_id ON habits (user_id);
CREATE INDEX IF NOT EXISTS idx_logs_date ON logs (date);
CREATE INDEX IF NOT EXISTS idx_logs_habit_id ON logs (habit_id);
"""


class HabitRepository:
    """Async wrapper around SQLite habit storage."""

    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize_sync(self) -> None:
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.executescript(SCHEMA)

    async def initialize(self) -> None:
        await asyncio.to_thread(self._initialize_sync)

    def _upsert_user_sync(self, user_id: int, username: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO users (user_id, username)
                VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET username = excluded.username
                """,
                (user_id, username),
            )

    async def upsert_user(self, user_id: int, username: str) -> None:
        await asyncio.to_thread(self._upsert_user_sync, user_id, username)

    def _list_users_sync(self) -> list[User]:
        with self._connect() as connection:
            cursor = connection.execute(
                "SELECT user_id, username FROM users ORDER BY user_id"
            )
            rows = cursor.fetchall()

        return [User(user_id=row["user_id"], username=row["username"]) for row in rows]

    async def list_users(self) -> list[User]:
        return await asyncio.to_thread(self._list_users_sync)

    def _add_habit_sync(self, user_id: int, habit_name: str) -> Habit:
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO habits (user_id, habit_name) VALUES (?, ?)",
                (user_id, habit_name),
            )
            habit_id = int(cursor.lastrowid)

        return Habit(id=habit_id, user_id=user_id, habit_name=habit_name)

    async def add_habit(self, user_id: int, habit_name: str) -> Habit:
        return await asyncio.to_thread(self._add_habit_sync, user_id, habit_name)

    def _list_habits_sync(self, user_id: int) -> list[Habit]:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT id, user_id, habit_name
                FROM habits
                WHERE user_id = ?
                ORDER BY id
                """,
                (user_id,),
            )
            rows = cursor.fetchall()

        return [
            Habit(
                id=row["id"],
                user_id=row["user_id"],
                habit_name=row["habit_name"],
            )
            for row in rows
        ]

    async def list_habits(self, user_id: int) -> list[Habit]:
        return await asyncio.to_thread(self._list_habits_sync, user_id)

    def _get_habit_sync(
        self,
        habit_id: int,
        user_id: int | None = None,
    ) -> Habit | None:
        query = """
            SELECT id, user_id, habit_name
            FROM habits
            WHERE id = ?
        """
        params: list[int] = [habit_id]
        if user_id is not None:
            query += " AND user_id = ?"
            params.append(user_id)

        with self._connect() as connection:
            cursor = connection.execute(query, params)
            row = cursor.fetchone()

        if row is None:
            return None

        return Habit(
            id=row["id"],
            user_id=row["user_id"],
            habit_name=row["habit_name"],
        )

    async def get_habit(self, habit_id: int, user_id: int | None = None) -> Habit | None:
        return await asyncio.to_thread(self._get_habit_sync, habit_id, user_id)

    def _delete_habit_sync(
        self,
        habit_id: int,
        user_id: int | None = None,
    ) -> Habit | None:
        habit = self._get_habit_sync(habit_id, user_id)
        if habit is None:
            return None

        query = "DELETE FROM habits WHERE id = ?"
        params: list[int] = [habit_id]
        if user_id is not None:
            query += " AND user_id = ?"
            params.append(user_id)

        with self._connect() as connection:
            connection.execute(query, params)

        return habit

    async def delete_habit(
        self,
        habit_id: int,
        user_id: int | None = None,
    ) -> Habit | None:
        return await asyncio.to_thread(self._delete_habit_sync, habit_id, user_id)

    def _mark_habit_status_sync(
        self,
        habit_id: int,
        target_date: str,
        status: CheckinStatus,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO logs (habit_id, date, status)
                VALUES (?, ?, ?)
                ON CONFLICT(habit_id, date) DO UPDATE SET status = excluded.status
                """,
                (habit_id, target_date, status),
            )

    async def mark_habit_status(
        self,
        habit_id: int,
        target_date: str,
        status: CheckinStatus,
    ) -> None:
        await asyncio.to_thread(self._mark_habit_status_sync, habit_id, target_date, status)

    def _list_habits_with_status_sync(
        self,
        user_id: int,
        target_date: str,
    ) -> list[HabitCheckin]:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT h.id, h.habit_name, l.status
                FROM habits h
                LEFT JOIN logs l
                    ON h.id = l.habit_id
                    AND l.date = ?
                WHERE h.user_id = ?
                ORDER BY h.id
                """,
                (target_date, user_id),
            )
            rows = cursor.fetchall()

        return [
            HabitCheckin(
                id=row["id"],
                habit_name=row["habit_name"],
                status=row["status"],
            )
            for row in rows
        ]

    async def list_habits_with_status(
        self,
        user_id: int,
        target_date: str,
    ) -> list[HabitCheckin]:
        return await asyncio.to_thread(
            self._list_habits_with_status_sync,
            user_id,
            target_date,
        )

    def _list_unchecked_habits_sync(
        self,
        user_id: int,
        target_date: str,
    ) -> list[Habit]:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                SELECT h.id, h.user_id, h.habit_name
                FROM habits h
                LEFT JOIN logs l
                    ON h.id = l.habit_id
                    AND l.date = ?
                WHERE h.user_id = ? AND l.status IS NULL
                ORDER BY h.id
                """,
                (target_date, user_id),
            )
            rows = cursor.fetchall()

        return [
            Habit(
                id=row["id"],
                user_id=row["user_id"],
                habit_name=row["habit_name"],
            )
            for row in rows
        ]

    async def list_unchecked_habits(
        self,
        user_id: int,
        target_date: str,
    ) -> list[Habit]:
        return await asyncio.to_thread(
            self._list_unchecked_habits_sync,
            user_id,
            target_date,
        )
