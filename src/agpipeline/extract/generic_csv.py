"""Extractor for a normalized CSV export with a metadata header.

Not every source is a formatted statement; some are exports. This handles a
``# key: value`` metadata header followed by a ``date,description,amount`` CSV
body. It shows the interface accommodating a structured source as cleanly as a
formatted one. The data is entirely invented.
"""

from __future__ import annotations

import csv
import io

from agpipeline.extract.base import ExtractionError, StatementExtractor
from agpipeline.ledger.models import Statement, StatementSummary, Transaction
from agpipeline.ledger.money import parse_money


def _parse_header(lines: list[str]) -> dict[str, str]:
    meta: dict[str, str] = {}
    for line in lines:
        if not line.startswith("#"):
            break
        key, _, value = line[1:].partition(":")
        meta[key.strip()] = value.strip()
    return meta


def _require(meta: dict[str, str], key: str) -> str:
    if key not in meta:
        raise ExtractionError(f"GenericCSV: missing header field '{key}'")
    return meta[key]


class GenericCsvExtractor(StatementExtractor):
    name = "generic_csv"

    def matches(self, text: str) -> bool:
        head = text.lstrip()
        return head.startswith("# institution:") and "date,description,amount" in text

    def parse(self, text: str) -> Statement:
        lines = text.strip().splitlines()
        meta = _parse_header(lines)

        body = "\n".join(line for line in lines if not line.startswith("#"))
        reader = csv.DictReader(io.StringIO(body))
        transactions: list[Transaction] = []
        for row in reader:
            if not row.get("date"):
                continue
            transactions.append(
                Transaction(
                    date=row["date"].strip(),
                    description=(row["description"] or "").strip(),
                    amount_cents=parse_money(row["amount"]),
                )
            )
        if not transactions:
            raise ExtractionError("GenericCSV: no transactions parsed")

        summary = StatementSummary(
            opening_balance_cents=parse_money(_require(meta, "opening_balance")),
            closing_balance_cents=parse_money(_require(meta, "closing_balance")),
            total_credits_cents=parse_money(_require(meta, "total_credits")),
            total_debits_cents=parse_money(_require(meta, "total_debits")),
        )
        return Statement(
            institution=_require(meta, "institution"),
            account_id=_require(meta, "account"),
            period_start=_require(meta, "period_start"),
            period_end=_require(meta, "period_end"),
            summary=summary,
            transactions=transactions,
        )
