"""Private SQLite file for the Atlas knowledge base.

Kept apart from the API's `netatlas.sqlite3`: the book index has a different
size profile and lifecycle, and a long import must not hold locks on the
operational history. WAL lets the API read progress while the CLI writes.
"""

from __future__ import annotations

import hashlib
import os
import sqlite3
import stat
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL UNIQUE,
    kind TEXT NOT NULL CHECK (kind IN ('pdf', 'markdown')),
    origin TEXT NOT NULL DEFAULT 'import',
    route TEXT,
    title TEXT NOT NULL,
    authors TEXT NOT NULL DEFAULT '[]',
    edition TEXT,
    language TEXT NOT NULL,
    category TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 50,
    enabled INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL CHECK (status IN
        ('pending', 'processing', 'indexed', 'partial', 'error', 'removed')),
    phase TEXT,
    error TEXT,
    size_bytes INTEGER NOT NULL,
    page_count INTEGER,
    pages_done INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    extract_seconds REAL NOT NULL DEFAULT 0,
    index_seconds REAL,
    imported_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    indexed_at TEXT
);
CREATE TABLE IF NOT EXISTS pages (
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page INTEGER NOT NULL,
    method TEXT NOT NULL CHECK (method IN ('text', 'ocr', 'none')),
    status TEXT NOT NULL CHECK (status IN
        ('ok', 'sparse', 'empty', 'garbled', 'failed')),
    bad_ratio REAL NOT NULL DEFAULT 0,
    noise_lines INTEGER NOT NULL DEFAULT 0,
    layer_candidate INTEGER,
    ocr_candidate INTEGER,
    printed_page INTEGER,
    printed_source TEXT CHECK (printed_source IN ('verified', 'inferred')),
    text TEXT NOT NULL DEFAULT '',
    error TEXT,
    seconds REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (document_id, page)
);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL,
    heading TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    tokens INTEGER NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    printed_start INTEGER,
    printed_end INTEGER,
    printed_source TEXT CHECK (printed_source IN ('verified', 'inferred')),
    chapter INTEGER,
    chapter_title TEXT,
    section TEXT,
    section_title TEXT,
    subsection TEXT,
    subsection_title TEXT,
    route TEXT,
    flags TEXT NOT NULL DEFAULT '[]',
    unreadable_lines INTEGER NOT NULL DEFAULT 0,
    UNIQUE (document_id, ordinal)
);
CREATE INDEX IF NOT EXISTS chunks_by_document ON chunks (document_id, chapter);
-- Optional semantic index: one vector (float32) per distinct chunk text, so
-- reindexing a document reuses the vectors of its unchanged chunks.
CREATE TABLE IF NOT EXISTS embeddings (
    digest BLOB NOT NULL,
    model TEXT NOT NULL,
    vector BLOB NOT NULL,
    PRIMARY KEY (digest, model)
);
-- External-content FTS5: the text is stored once, in `chunks`.
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    heading, text,
    content='chunks', content_rowid='id',
    tokenize="unicode61 remove_diacritics 2"
);
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, heading, text)
    VALUES (new.id, new.heading, new.text);
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, heading, text)
    VALUES ('delete', old.id, old.heading, old.text);
END;
"""


def chunk_digest(heading: str, text: str) -> bytes:
    """Identity of a chunk's content, independent of its row id."""
    return hashlib.sha256(f"{heading}\n{text}".encode()).digest()


def private_directory(path: Path) -> Path:
    """Create or accept a directory owned by the current user with mode 0700.

    Missing ancestors are created 0700 too (mkdir's `parents` would use the
    umask), so a knowledge directory inside the API state stays private.
    """
    missing = []
    current = path
    while not current.exists():
        missing.append(current)
        current = current.parent
    for directory in reversed(missing):
        directory.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.getuid()
        or info.st_mode & 0o077
    ):
        raise PermissionError("diretório privado requer dono atual e modo 0700")
    return path


def private_file(path: Path) -> Path:
    """Create or accept a regular, single-link file with mode 0600."""
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
        ):
            raise PermissionError("arquivo privado requer modo 0600 e dono atual")
    finally:
        os.close(fd)
    return path


@contextmanager
def connect(database: Path) -> Iterator[sqlite3.Connection]:
    """One short connection per unit of work; commit on success, else rollback."""
    db = sqlite3.connect(database, timeout=5)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        with db:
            yield db
    finally:
        db.close()


def fts5_available() -> bool:
    """FTS5 is compiled into most SQLite builds, but this is checked, not assumed."""
    try:
        db = sqlite3.connect(":memory:")
        try:
            db.execute("CREATE VIRTUAL TABLE probe USING fts5(x)")
        finally:
            db.close()
    except sqlite3.OperationalError:
        return False
    return True


def initialize(database: Path) -> None:
    if not fts5_available():
        raise ValueError("SQLite sem FTS5: a base de conhecimento requer FTS5")
    private_file(database)
    with connect(database) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1):
            raise ValueError("versão do banco de conhecimento não suportada")
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        _add_missing_columns(db)
        db.execute("PRAGMA user_version=1")


# Columns added after the first local databases were created. ALTER TABLE
# keeps existing rows (and the extracted pages) intact.
_LATE_COLUMNS = (
    ("documents", "origin", "TEXT NOT NULL DEFAULT 'import'"),
    ("documents", "route", "TEXT"),
    ("chunks", "route", "TEXT"),
)


def _add_missing_columns(db: sqlite3.Connection) -> None:
    for table, column, definition in _LATE_COLUMNS:
        present = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
        if column not in present:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
