"""SQLite privacy, SQL injection, atomicity, retention and reopen regression."""

import os
import sqlite3

import pytest

from netatlas.persistence import Store


def test_transaction_rollback_reopen_and_retention(tmp_path):
    root = tmp_path / "state"
    store = Store(root, retention=2)
    for index in range(3):
        with store.transaction() as db:
            store.put(db, "diagnostics", {"index": index})
    assert store.path.stat().st_mode & 0o777 == 0o600
    assert root.stat().st_mode & 0o777 == 0o700
    with pytest.raises(RuntimeError), store.transaction() as db:
        store.put(db, "devices", {"mac": "synthetic"})
        raise RuntimeError("simulate failure")
    reopened = Store(root)
    assert reopened.page("devices", 10, 0)["total"] == 0
    assert [
        row["data"]["index"] for row in reopened.page("diagnostics", 10, 0)["items"]
    ] == [2, 1]
    with store.transaction() as db:
        store.put(db, "settings", {"value": 1}, "x'; DROP TABLE settings;--")
    assert reopened.get("settings", "x'; DROP TABLE settings;--") == {"value": 1}
    with pytest.raises(ValueError):
        store.page("devices; DROP TABLE devices", 10, 0)
    with store.transaction() as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_closed_connection_even_on_error(tmp_path):
    store = Store(tmp_path / "state")
    with pytest.raises(RuntimeError), store.transaction() as db:
        raise RuntimeError
    with pytest.raises(sqlite3.ProgrammingError):
        db.execute("SELECT 1")


def test_private_directory_and_file_checks(tmp_path):
    public = tmp_path / "public"
    public.mkdir(mode=0o755)
    with pytest.raises(ValueError):
        Store(public)
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    target = private / "target"
    target.touch(mode=0o600)
    (private / "netatlas.sqlite3").symlink_to(target)
    with pytest.raises(OSError):
        Store(private)


def test_write_failure_preserves_all_projections(tmp_path):
    store = Store(tmp_path / "state")
    with pytest.raises(ValueError), store.transaction() as db:
        store.put(db, "metrics", {"ok": True})
        store.put(db, "alerts", {"invalid": float("nan")})
    assert store.page("metrics", 10, 0)["total"] == 0


def test_byte_retention_and_upsert(tmp_path):
    store = Store(tmp_path / "state")
    payload = "x" * (12 * 1024 * 1024)
    with store.transaction() as db:
        for _ in range(3):
            store.put(db, "diagnostics", payload)
        store.put(db, "settings", {"version": 1}, "config")
        store.put(db, "settings", {"version": 2}, "config")
    assert store.page("diagnostics", 10, 0)["total"] == 2
    assert store.get("settings", "config") == {"version": 2}
    with pytest.raises(ValueError), store.transaction() as db:
        store.put(db, "diagnostics", "x" * (16 * 1024 * 1024))


def test_future_schema_rejected_without_downgrade(tmp_path):
    store = Store(tmp_path / "state")
    with store.transaction() as db:
        db.execute("PRAGMA user_version=99")
    with pytest.raises(ValueError, match="versão"):
        Store(tmp_path / "state")
    with store.transaction() as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 99


def test_invalid_retention_rejected(tmp_path):
    with pytest.raises(ValueError, match="retenção"):
        Store(tmp_path / "state", retention=-1)


@pytest.mark.parametrize("kind", ["fifo", "hardlink", "public-file", "directory"])
def test_unsafe_database_file_rejected(tmp_path, kind):
    root = tmp_path / "private"
    root.mkdir(mode=0o700)
    path = root / "netatlas.sqlite3"
    if kind == "fifo":
        os.mkfifo(path, mode=0o600)
    elif kind == "hardlink":
        original = root / "original"
        original.touch(mode=0o600)
        path.hardlink_to(original)
    elif kind == "public-file":
        path.touch(mode=0o644)
        path.chmod(0o644)
    else:
        path.mkdir(mode=0o700)
    with pytest.raises((ValueError, OSError)):
        Store(root)


def test_symlink_state_directory_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir(mode=0o700)
    link = tmp_path / "link"
    link.symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="diretório"):
        Store(link)
