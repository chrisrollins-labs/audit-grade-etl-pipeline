"""Extractor for the synthetic "Meridian Savings" layout.

A deliberately different shape from DemoBank: labeled-column header, US-format
dates, and accounting-style parenthesized negatives. Same interface, same
reconciliation gate. The data is entirely invented.
"""

from __future__ import annotations

import re

from agpipeline.extract.base import ExtractionError, StatementExtractor
from agpipeline.ledger.models import Statement, StatementSummary, Transaction
from agpipeline.ledger.money import parse_money

_ACCT = re.compile(r"^Acct #:\s*(.+)$", re.MULTILINE)
_PERIOD = re.compile(
    r"^Period:\s*(\d{2}/\d{2}/\d{4})\s+through\s+(\d{2}/\d{2}/\d{4})$", re.MULTILINE
)
_BEGIN = re.compile(r"^Beginning Balance\s+(.+)$", re.MULTILINE)
_ENDING = re.compile(r"^Ending Balance\s+(.+)$", re.MULTILINE)
_CREDITS = re.compile(r"^Deposits & Credits\s+(.+)$", re.MULTILINE)
_DEBITS = re.compile(r"^Withdrawals & Debits\s+(.+)$", re.MULTILINE)
_TXN = re.compile(
    r"^(\d{2}/\d{2}/\d{4})\s+(.+?)\s{2,}(\(?\$?[\d,]+\.\d{2}\)?)\s*$",
    re.MULTILINE,
)


def _iso(us_date: str) -> str:
    month, day, year = us_date.split("/")
    return f"{year}-{month}-{day}"


def _field(pattern: re.Pattern[str], text: str, label: str) -> str:
    match = pattern.search(text)
    if not match:
        raise ExtractionError(f"Meridian: missing {label}")
    return match.group(1).strip()


class MeridianSavingsExtractor(StatementExtractor):
    name = "meridian_savings"

    def matches(self, text: str) -> bool:
        return "MERIDIAN SAVINGS" in text

    def parse(self, text: str) -> Statement:
        account = _field(_ACCT, text, "account")
        period = _PERIOD.search(text)
        if not period:
            raise ExtractionError("Meridian: missing period")

        transactions = [
            Transaction(
                date=_iso(m.group(1)),
                description=m.group(2).strip(),
                amount_cents=parse_money(m.group(3)),
            )
            for m in _TXN.finditer(text)
        ]
        if not transactions:
            raise ExtractionError("Meridian: no transactions parsed")

        summary = StatementSummary(
            opening_balance_cents=parse_money(_field(_BEGIN, text, "beginning balance")),
            closing_balance_cents=parse_money(_field(_ENDING, text, "ending balance")),
            total_credits_cents=parse_money(_field(_CREDITS, text, "credits")),
            total_debits_cents=parse_money(_field(_DEBITS, text, "debits")),
        )
        return Statement(
            institution="Meridian Savings",
            account_id=account,
            period_start=_iso(period.group(1)),
            period_end=_iso(period.group(2)),
            summary=summary,
            transactions=transactions,
        )
