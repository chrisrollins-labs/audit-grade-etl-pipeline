import sqlite3

from agpipeline.categorize import (
    CLASSIFIER_VERSION,
    categorize_transactions,
    classify,
)
from agpipeline.extract import default_registry
from agpipeline.ingest import ingest_statement


def test_classify_basic_rules() -> None:
    assert classify("PAYROLL DIRECT DEPOSIT") == "Income:Payroll"
    assert classify("GROCERY MART 123") == "Food:Groceries"
    assert classify("something unmapped") == "Uncategorized"


def test_classify_date_aware_cutover() -> None:
    assert classify("RENT PAYMENT", date="2026-01-12") == "Housing:Rent:PriorLease"
    assert classify("RENT PAYMENT", date="2026-02-15") == "Housing:Rent:NewLease"


def test_classify_account_aware_rule() -> None:
    assert classify("TRANSFER TO CHECKING", account_key="MER-SAV-4400") == "Transfers:Internal"
    assert classify("TRANSFER TO CHECKING", account_key="OTHER") == "Transfers:External"


def _ingest(conn: sqlite3.Connection, text: str) -> None:
    registry = default_registry()
    statement = registry.extract(text)
    ingest_statement(
        conn,
        statement=statement,
        source_bytes=text.encode(),
        source_name="s.txt",
        loader_name=registry.sniff(text).name,
    )


def test_categorize_transactions_stamps_version(db: sqlite3.Connection, demobank_text: str) -> None:
    _ingest(db, demobank_text)
    stats = categorize_transactions(db)
    assert stats.updated == 5
    versions = {
        row["classifier_version"]
        for row in db.execute("SELECT classifier_version FROM transactions")
    }
    assert versions == {CLASSIFIER_VERSION}


def test_no_downgrade_protects_real_categories(db: sqlite3.Connection, demobank_text: str) -> None:
    _ingest(db, demobank_text)
    categorize_transactions(db)  # everything gets a real category

    # Re-run with empty rules: every classify would return Uncategorized.
    stats = categorize_transactions(db, rules=[])
    assert stats.updated == 0
    assert stats.protected_no_downgrade == 5


def test_manual_lock_is_never_reclassified(db: sqlite3.Connection, demobank_text: str) -> None:
    _ingest(db, demobank_text)
    categorize_transactions(db)
    db.execute(
        """
        UPDATE transactions SET review_locked = 1, reviewed_by = 'analyst-manual',
               category = 'Manual:Special'
        WHERE description LIKE '%COFFEE%'
        """
    )
    db.commit()

    stats = categorize_transactions(db)
    assert stats.protected_locked == 1
    kept = db.execute(
        "SELECT category FROM transactions WHERE description LIKE '%COFFEE%'"
    ).fetchone()
    assert kept["category"] == "Manual:Special"
