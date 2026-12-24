"""Private SQLite storage with atomic projections and bounded history."""

from __future__ import annotations

import json
import os
import sqlite3
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TABLES = frozenset(
    {"devices", "diagnostics", "metrics", "events", "alerts", "settings"}
)


class Store:
    """One connection per transaction; SQL identifiers come from a fixed allowlist."""

    def __init__(self, directory: Path, retention: int = 1000) -> None:
        if type(retention) is not int or not 1 <= retention <= 10000:
            raise ValueError("retenção deve estar entre 1 e 10000 registros")
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = directory.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
        ):
            raise ValueError("diretório SQLite requer dono atual e modo 0700")
        self.path = directory / "netatlas.sqlite3"
        self.retention = retention
        fd = os.open(
            self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600
        )
        try:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077
                or info.st_nlink != 1
            ):
                raise ValueError("SQLite requer arquivo privado regular 0600")
        finally:
            os.close(fd)
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise ValueError("versão SQLite não suportada")
            for table in sorted(TABLES):
                db.execute(
                    f"CREATE TABLE IF NOT EXISTS {table} ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE, "
                    "created_at TEXT NOT NULL, data TEXT NOT NULL)"
                )
            db.execute("PRAGMA user_version=1")

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Rollback every failed write; bound SQLite lock waits to two seconds."""
        db = sqlite3.connect(self.path, timeout=2)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA busy_timeout=2000")
            page_size = db.execute("PRAGMA page_size").fetchone()[0]
            page_limit = (256 * 1024 * 1024) // page_size
            db.execute(f"PRAGMA max_page_count={page_limit}")
            with db:
                yield db
        finally:
            db.close()

    def put(
        self, db: sqlite3.Connection, table: str, data: Any, key: str | None = None
    ) -> int:
        """Insert or replace an engine payload inside a caller transaction."""
        if table not in TABLES:
            raise ValueError("coleção inválida")
        payload = json.dumps(data, allow_nan=False, separators=(",", ":"))
        if len(payload.encode()) > 16 * 1024 * 1024:
            raise ValueError("registro excede limite de persistência")
        cursor = db.execute(
            f"INSERT INTO {table}(key, created_at, data) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET "
            "created_at=excluded.created_at, data=excluded.data",
            (key, datetime.now(UTC).isoformat(), payload),
        )
        if table != "settings":
            db.execute(
                f"DELETE FROM {table} WHERE id NOT IN "
                f"(SELECT id FROM {table} ORDER BY id DESC LIMIT ?)",
                (self.retention,),
            )
            db.execute(
                f"DELETE FROM {table} WHERE id IN (SELECT id FROM "
                f"(SELECT id, SUM(length(CAST(data AS BLOB))) OVER "
                f"(ORDER BY id DESC) AS bytes FROM {table}) WHERE bytes > ?)",
                (32 * 1024 * 1024,),
            )
        return cursor.lastrowid or 0

    def get(self, table: str, key: str) -> Any:
        """Read an internal keyed snapshot, returning None when absent."""
        if table not in TABLES:
            raise ValueError("coleção inválida")
        with self.transaction() as db:
            row = db.execute(f"SELECT data FROM {table} WHERE key=?", (key,)).fetchone()
        return json.loads(row["data"]) if row else None

    def page(self, table: str, limit: int, offset: int) -> dict[str, Any]:
        """Read count and page from the same SQLite snapshot."""
        if table not in TABLES - {"settings"} or not 1 <= limit <= 100 or offset < 0:
            raise ValueError("paginação ou coleção inválida")
        with self.transaction() as db:
            db.execute("BEGIN")
            total = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            rows = db.execute(
                f"SELECT id, created_at, data FROM {table} "
                "ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "items": [
                {
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "schema_version": 1,
                    "data": json.loads(row["data"]),
                }
                for row in rows
            ],
        }
