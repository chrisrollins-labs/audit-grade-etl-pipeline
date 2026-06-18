"""Idempotent, versioned migrations (the single source of schema truth).

Each migration has a monotonic version and a tuple of operations. An operation
is either a SQL string or a callable that runs Python logic against the
connection — needed for genuinely idempotent DDL like "add this column only if
it is missing", which SQL alone cannot express in SQLite. The runner records
each applied version in ``_schema_migrations`` and skips versions already
applied, so ``migrate`` is safe to call on every startup.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone

Operation = str | Callable[[sqlite3.Connection], None]


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    operations: tuple[Operation, ...]


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row["name"] == column for row in rows)


def _add_column_if_missing(
    table: str, column: str, decl: str
) -> Callable[[sqlite3.Connection], None]:
    """Build an idempotent ADD COLUMN operation (SQLite has no IF NOT EXISTS)."""

    def op(conn: sqlite3.Connection) -> None:
        if not _column_exists(conn, table, column):
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    return op


_BASE_SCHEMA: tuple[Operation, ...] = (
    """
    CREATE TABLE IF NOT EXISTS accounts (
        id            INTEGER PRIMARY KEY,
        account_key   TEXT NOT NULL UNIQUE,
        institution   TEXT NOT NULL,
        display_name  TEXT NOT NULL,
        kind          TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS statements (
        id                     INTEGER PRIMARY KEY,
        account_key            TEXT NOT NULL REFERENCES accounts(account_key),
        period_start           TEXT NOT NULL,
        period_end             TEXT NOT NULL,
        opening_balance_cents  INTEGER NOT NULL,
        closing_balance_cents  INTEGER NOT NULL,
        source_sha256          TEXT NOT NULL,
        UNIQUE (account_key, period_start, period_end)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS transactions (
        id                  INTEGER PRIMARY KEY,
        statement_id        INTEGER NOT NULL REFERENCES statements(id) ON DELETE CASCADE,
        posted_date         TEXT NOT NULL,
        description         TEXT NOT NULL,
        amount_cents        INTEGER NOT NULL,
        category            TEXT,
        classifier_version  TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS ingestion_log (
        id             INTEGER PRIMARY KEY,
        loader_name    TEXT NOT NULL,
        source_sha256  TEXT NOT NULL,
        source_name    TEXT NOT NULL,
        rows_ingested  INTEGER NOT NULL DEFAULT 0,
        ingested_at    TEXT NOT NULL,
        UNIQUE (loader_name, source_sha256)
    )
    """,
)

MIGRATIONS: list[Migration] = [
    Migration(1, "base_schema", _BASE_SCHEMA),
    Migration(
        2,
        "manual_override_columns",
        (
            # Manual analyst edits must survive automated re-runs, so a locked
            # row records who set it. Added idempotently.
            _add_column_if_missing("transactions", "review_locked", "INTEGER NOT NULL DEFAULT 0"),
            _add_column_if_missing("transactions", "reviewed_by", "TEXT"),
        ),
    ),
    Migration(
        3,
        "enrichment_and_indexes",
        (
            """
            CREATE TABLE IF NOT EXISTS transaction_enrichment (
                transaction_id INTEGER PRIMARY KEY REFERENCES transactions(id) ON DELETE CASCADE,
                merchant       TEXT,
                note           TEXT
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_transactions_statement ON transactions(statement_id)",
            "CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category)",
        ),
    ),
]


def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS _schema_migrations (
            version    INTEGER PRIMARY KEY,
            name       TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )


def applied_versions(conn: sqlite3.Connection) -> set[int]:
    _ensure_migrations_table(conn)
    rows = conn.execute("SELECT version FROM _schema_migrations").fetchall()
    return {int(row["version"]) for row in rows}


def migrate(conn: sqlite3.Connection, migrations: list[Migration] | None = None) -> list[int]:
    """Apply every pending migration in order; return the versions applied now.

    Each migration runs in its own transaction, so a failure leaves the schema
    at the last cleanly applied version rather than half-migrated.
    """
    to_apply = sorted(migrations or MIGRATIONS, key=lambda m: m.version)
    done = applied_versions(conn)
    newly_applied: list[int] = []

    for migration in to_apply:
        if migration.version in done:
            continue
        with conn:  # BEGIN / COMMIT, or ROLLBACK on exception
            for operation in migration.operations:
                if callable(operation):
                    operation(conn)
                else:
                    conn.execute(operation)
            conn.execute(
                "INSERT INTO _schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (migration.version, migration.name, datetime.now(timezone.utc).isoformat()),
            )
        newly_applied.append(migration.version)

    return newly_applied
