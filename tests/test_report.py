import sqlite3
from pathlib import Path

from openpyxl import load_workbook

from agpipeline.categorize import categorize_transactions
from agpipeline.extract import default_registry
from agpipeline.ingest import ingest_statement
from agpipeline.report import build_workbook


def _prepare(conn: sqlite3.Connection, text: str) -> None:
    registry = default_registry()
    statement = registry.extract(text)
    ingest_statement(
        conn,
        statement=statement,
        source_bytes=text.encode(),
        source_name="s.txt",
        loader_name=registry.sniff(text).name,
    )
    categorize_transactions(conn)


def test_build_workbook_writes_transactions_and_summary(
    db: sqlite3.Connection, demobank_text: str, tmp_path: Path
) -> None:
    _prepare(db, demobank_text)
    out = build_workbook(db, tmp_path / "ledger.xlsx")
    assert out.exists()

    workbook = load_workbook(out)
    assert workbook.sheetnames == ["Transactions", "Category Summary"]

    tx = workbook["Transactions"]
    assert [c.value for c in tx[1]] == ["Date", "Account", "Description", "Category", "Amount"]
    assert tx.max_row == 6  # header + 5 transactions

    summary = workbook["Category Summary"]
    # The total is a live cross-sheet formula, not a precomputed number.
    assert str(summary["B2"].value).startswith("=SUMIF(")
