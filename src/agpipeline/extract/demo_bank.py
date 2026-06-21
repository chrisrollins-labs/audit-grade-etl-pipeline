"""Extractor for the synthetic "DemoBank" checking layout (pipe-delimited).

Illustrates the common shape of an institution-specific parser: pull the labeled
header fields, then parse the transaction lines in this institution's format.
The data is entirely invented.
"""

from __future__ import annotations

import re

from agpipeline.extract.base import ExtractionError, StatementExtractor
from agpipeline.ledger.models import Statement, StatementSummary, Transaction
from agpipeline.ledger.money import parse_money

_LABEL = {
    "account": re.compile(r"^Account:\s*(.+)$", re.MULTILINE),
    "period": re.compile(r"^Statement Period:\s*(\S+)\s*-\s*(\S+)$", re.MULTILINE),
    "opening": re.compile(r"^Opening Balance:\s*(.+)$", re.MULTILINE),
    "closing": re.compile(r"^Closing Balance:\s*(.+)$", re.MULTILINE),
    "deposits": re.compile(r"^Total Deposits:\s*(.+)$", re.MULTILINE),
    "withdrawals": re.compile(r"^Total Withdrawals:\s*(.+)$", re.MULTILINE),
}
_TXN = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*\|\s*(.+?)\s*\|\s*(.+)$", re.MULTILINE)


def _field(pattern: re.Pattern[str], text: str, label: str) -> str:
    match = pattern.search(text)
    if not match:
        raise ExtractionError(f"DemoBank: missing {label}")
    return match.group(1).strip()


class DemoBankCheckingExtractor(StatementExtractor):
    name = "demo_bank_checking"

    def matches(self, text: str) -> bool:
        return "DEMOBANK CHECKING" in text

    def parse(self, text: str) -> Statement:
        account = _field(_LABEL["account"], text, "account")
        period = _LABEL["period"].search(text)
        if not period:
            raise ExtractionError("DemoBank: missing statement period")

        transactions = [
            Transaction(
                date=m.group(1),
                description=m.group(2).strip(),
                amount_cents=parse_money(m.group(3)),
            )
            for m in _TXN.finditer(text)
        ]
        if not transactions:
            raise ExtractionError("DemoBank: no transactions parsed")

        summary = StatementSummary(
            opening_balance_cents=parse_money(_field(_LABEL["opening"], text, "opening")),
            closing_balance_cents=parse_money(_field(_LABEL["closing"], text, "closing")),
            total_credits_cents=parse_money(_field(_LABEL["deposits"], text, "deposits")),
            total_debits_cents=parse_money(_field(_LABEL["withdrawals"], text, "withdrawals")),
        )
        return Statement(
            institution="DemoBank",
            account_id=account,
            period_start=period.group(1),
            period_end=period.group(2),
            summary=summary,
            transactions=transactions,
        )
