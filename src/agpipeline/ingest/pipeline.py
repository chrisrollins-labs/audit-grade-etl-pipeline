"""Idempotent ingestion of a reconciled statement into the database.

Ingestion is keyed by the source file's SHA-256 recorded in ``ingestion_log``.
A file already logged for a loader is skipped; a new file inserts its account,
statement, and transactions in a single transaction and records the hash. Re-
running the pipeline over a folder is therefore safe and cheap.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

from agpipeline.ingest.dedup import sha256_bytes
from agpipeline.ledger.models import Statement


@dataclass(frozen=True)
class IngestResult:
    status: Literal["ingested", "skipped"]
    source_sha256: str
    rows: int


def _already_ingested(conn: sqlite3.Connection, loader_name: str, sha: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM ingestion_log WHERE loader_name = ? AND source_sha256 = ?",
        (loader_name, sha),
    ).fetchone()
    return row is not None


def _upsert_account(conn: sqlite3.Connection, statement: Statement) -> None:
    conn.execute(
        """
        INSERT INTO accounts (account_key, institution, display_name, kind)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (account_key) DO NOTHING
        """,
        (statement.account_id, statement.institution, statement.account_id, "statement"),
    )


def _insert_statement(conn: sqlite3.Connection, statement: Statement, sha: str) -> int:
    cur = conn.execute(
        """
        INSERT INTO statements
            (account_key, period_start, period_end,
             opening_balance_cents, closing_balance_cents, source_sha256)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT (account_key, period_start, period_end) DO NOTHING
        """,
        (
            statement.account_id,
            statement.period_start,
            statement.period_end,
            statement.summary.opening_balance_cents,
            statement.summary.closing_balance_cents,
            sha,
        ),
    )
    if cur.lastrowid and cur.rowcount:
        return int(cur.lastrowid)
    existing = conn.execute(
        """
        SELECT id FROM statements
        WHERE account_key = ? AND period_start = ? AND period_end = ?
        """,
        (statement.account_id, statement.period_start, statement.period_end),
    ).fetchone()
    return int(existing["id"])


def _insert_transactions(conn: sqlite3.Connection, statement_id: int, statement: Statement) -> int:
    conn.executemany(
        """
        INSERT INTO transactions (statement_id, posted_date, description, amount_cents, category)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (statement_id, t.date, t.description, t.amount_cents, t.category)
            for t in statement.transactions
        ],
    )
    return len(statement.transactions)


def ingest_statement(
    conn: sqlite3.Connection,
    *,
    statement: Statement,
    source_bytes: bytes,
    source_name: str,
    loader_name: str,
) -> IngestResult:
    sha = sha256_bytes(source_bytes)
    if _already_ingested(conn, loader_name, sha):
        return IngestResult("skipped", sha, 0)

    with conn:  # single transaction: account + statement + transactions + log
        _upsert_account(conn, statement)
        statement_id = _insert_statement(conn, statement, sha)
        rows = _insert_transactions(conn, statement_id, statement)
        conn.execute(
            """
            INSERT INTO ingestion_log
                (loader_name, source_sha256, source_name, rows_ingested, ingested_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (loader_name, sha, source_name, rows, datetime.now(timezone.utc).isoformat()),
        )
    return IngestResult("ingested", sha, rows)
