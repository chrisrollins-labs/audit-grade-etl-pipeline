import pytest

from agpipeline.extract import ExtractionError, default_registry, reconcile
from agpipeline.ledger.models import Statement, StatementSummary, Transaction


def _statement(closing: int) -> Statement:
    return Statement(
        institution="Demo",
        account_id="A-1",
        period_start="2026-01-01",
        period_end="2026-01-31",
        summary=StatementSummary(
            opening_balance_cents=10000,
            closing_balance_cents=closing,
            total_credits_cents=5000,
            total_debits_cents=-2000,
        ),
        transactions=[
            Transaction("2026-01-02", "DEPOSIT", 5000),
            Transaction("2026-01-10", "PAYMENT", -2000),
        ],
    )


def test_reconcile_passes_when_totals_tie() -> None:
    reconcile(_statement(closing=13000))  # 10000 + 5000 - 2000


def test_reconcile_fails_on_balance_mismatch() -> None:
    with pytest.raises(ExtractionError, match="balance identity failed"):
        reconcile(_statement(closing=13001))  # one cent off


def test_reconcile_fails_on_bad_credit_total() -> None:
    bad = Statement(
        institution="Demo",
        account_id="A-1",
        period_start="2026-01-01",
        period_end="2026-01-31",
        # Balance ties, but the stated credit total is one cent short.
        summary=StatementSummary(10000, 13000, total_credits_cents=4999, total_debits_cents=-2000),
        transactions=[
            Transaction("2026-01-02", "DEPOSIT", 5000),
            Transaction("2026-01-10", "PAYMENT", -2000),
        ],
    )
    with pytest.raises(ExtractionError, match="credit total failed"):
        reconcile(bad)


def test_registry_raises_on_unknown_document() -> None:
    with pytest.raises(ExtractionError, match="no registered extractor"):
        default_registry().extract("a document from an institution we do not handle")
