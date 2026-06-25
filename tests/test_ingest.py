import sqlite3

from agpipeline.extract import default_registry
from agpipeline.ingest import ingest_statement


def _load(conn: sqlite3.Connection, text: str) -> None:
    registry = default_registry()
    extractor = registry.sniff(text)
    statement = registry.extract(text)
    ingest_statement(
        conn,
        statement=statement,
        source_bytes=text.encode(),
        source_name="demobank.txt",
        loader_name=extractor.name,
    )


def _txn_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COUNT(*) AS n FROM transactions").fetchone()["n"])


def test_ingest_loads_account_statement_and_transactions(
    db: sqlite3.Connection, demobank_text: str
) -> None:
    registry = default_registry()
    statement = registry.extract(demobank_text)
    result = ingest_statement(
        db,
        statement=statement,
        source_bytes=demobank_text.encode(),
        source_name="demobank.txt",
        loader_name="demo_bank_checking",
    )
    assert result.status == "ingested"
    assert result.rows == 5
    assert _txn_count(db) == 5
    assert db.execute("SELECT COUNT(*) AS n FROM accounts").fetchone()["n"] == 1


def test_ingest_is_idempotent_on_identical_bytes(
    db: sqlite3.Connection, demobank_text: str
) -> None:
    _load(db, demobank_text)
    before = _txn_count(db)

    registry = default_registry()
    statement = registry.extract(demobank_text)
    result = ingest_statement(
        db,
        statement=statement,
        source_bytes=demobank_text.encode(),
        source_name="demobank_again.txt",
        loader_name="demo_bank_checking",
    )
    assert result.status == "skipped"
    assert result.rows == 0
    assert _txn_count(db) == before  # no duplicate rows
