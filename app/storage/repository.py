from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone

from app.models import HistoryEntry, Result


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class HistoryRepository:
    """Stores every processed request in SQLite so it survives restart."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        parent = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(parent, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS request_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    request_text TEXT NOT NULL,
                    requested_id TEXT NOT NULL,
                    result TEXT NOT NULL CHECK (result IN ('FOUND', 'NOT_FOUND', 'ERROR')),
                    response_text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def add(
        self,
        *,
        user_id: int | None,
        request_text: str,
        requested_id: str,
        result: Result,
        response_text: str,
        created_at: str | None = None,
    ) -> HistoryEntry:
        timestamp = created_at or utc_now_iso()
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO request_history
                    (user_id, request_text, requested_id, result, response_text, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, request_text, requested_id, result.value, response_text, timestamp),
            )
            row_id = int(cursor.lastrowid)
            connection.commit()

        entry = self.get(row_id)
        if entry is None:
            raise RuntimeError("failed to read inserted history entry")
        return entry

    def get(self, request_id: int) -> HistoryEntry | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM request_history WHERE id = ?",
                (request_id,),
            ).fetchone()
        return self._row_to_entry(row) if row is not None else None

    def list_all(self) -> list[HistoryEntry]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM request_history ORDER BY id ASC"
            ).fetchall()
        return [self._row_to_entry(row) for row in rows]

    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> HistoryEntry:
        return HistoryEntry(
            id=row["id"],
            user_id=row["user_id"],
            request_text=row["request_text"],
            requested_id=row["requested_id"],
            result=Result(row["result"]),
            response_text=row["response_text"],
            created_at=row["created_at"],
        )
