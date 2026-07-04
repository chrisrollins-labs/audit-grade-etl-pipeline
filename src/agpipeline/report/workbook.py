"""Generate an audit-ready deliverable workbook from the database.

A transactions sheet with one row per line, and a category-summary sheet that
totals by category with a cross-sheet ``SUMIF`` formula rather than a
pre-computed number — so the deliverable recomputes itself if a reviewer edits
a row. Amounts are written as dollars for readability; the database remains the
integer-cents source of truth.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from openpyxl import Workbook

_CURRENCY = "#,##0.00;(#,##0.00)"


def build_workbook(conn: sqlite3.Connection, out_path: str | Path) -> Path:
    rows = conn.execute(
        """
        SELECT s.account_key, t.posted_date, t.description,
               COALESCE(t.category, 'Uncategorized') AS category, t.amount_cents
        FROM transactions t
        JOIN statements s ON s.id = t.statement_id
        ORDER BY t.posted_date, s.account_key
        """
    ).fetchall()

    workbook = Workbook()
    tx = workbook.active
    tx.title = "Transactions"
    tx.append(["Date", "Account", "Description", "Category", "Amount"])
    for row in rows:
        tx.append(
            [
                row["posted_date"],
                row["account_key"],
                row["description"],
                row["category"],
                row["amount_cents"] / 100,
            ]
        )
        tx.cell(row=tx.max_row, column=5).number_format = _CURRENCY

    categories = sorted({row["category"] for row in rows})
    summary = workbook.create_sheet("Category Summary")
    summary.append(["Category", "Total"])
    for offset, category in enumerate(categories, start=2):
        summary.cell(row=offset, column=1, value=category)
        total = summary.cell(row=offset, column=2)
        total.value = f"=SUMIF(Transactions!$D:$D,A{offset},Transactions!$E:$E)"
        total.number_format = _CURRENCY

    out = Path(out_path)
    workbook.save(out)
    return out
