import sqlite3

from agpipeline.db import applied_versions, connect, migrate
from agpipeline.db.migrations import MIGRATIONS


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def _tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    return {row["name"] for row in rows}


def test_migrate_applies_all_then_is_idempotent() -> None:
    conn = connect(":memory:")
    first = migrate(conn)
    assert first == [m.version for m in MIGRATIONS]

    second = migrate(conn)
    assert second == []  # nothing left to apply
    assert applied_versions(conn) == {m.version for m in MIGRATIONS}


def test_manual_override_columns_added_idempotently() -> None:
    conn = connect(":memory:")
    migrate(conn)
    cols = _columns(conn, "transactions")
    assert "review_locked" in cols
    assert "reviewed_by" in cols
    # Re-running must not fail on the already-present columns.
    migrate(conn)


def test_enrichment_table_and_indexes_exist() -> None:
    conn = connect(":memory:")
    migrate(conn)
    assert "transaction_enrichment" in _tables(conn)
    indexes = {
        row["name"] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='index'")
    }
    assert "idx_transactions_category" in indexes
