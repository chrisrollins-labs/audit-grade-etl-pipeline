"""The extractor contract and the reconciliation gate.

Every institution has its own statement layout, so every institution gets its
own parser — but they all implement one interface and all pass through the same
reconciliation gate. The gate is the point of the whole design: a parser is not
allowed to load data that does not tie out to the statement's own stated totals,
to the penny. A mismatch fails loudly rather than quietly corrupting the ledger.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from agpipeline.ledger.models import Statement
from agpipeline.ledger.money import format_cents


class ExtractionError(Exception):
    """Base for extraction failures."""


class ReconciliationError(ExtractionError):
    """Parsed data did not tie out to the statement's stated totals."""


class StatementExtractor(ABC):
    """One institution's statement parser."""

    #: Stable identifier, recorded on ingested rows.
    name: str

    @abstractmethod
    def matches(self, text: str) -> bool:
        """Cheap check: does this look like a statement this parser handles?"""

    @abstractmethod
    def parse(self, text: str) -> Statement:
        """Parse the (already text-extracted) statement into a Statement."""


def reconcile(statement: Statement) -> None:
    """Enforce the penny-exact reconciliation gates. Raises on any mismatch.

    Three independent checks, so a parser bug shows up as a specific failure:
    the balance identity, the credit total, and the debit total.
    """
    summary = statement.summary

    expected_close = summary.opening_balance_cents + statement.computed_net_cents
    if expected_close != summary.closing_balance_cents:
        raise ReconciliationError(
            f"balance identity failed for {statement.account_id}: "
            f"opening {format_cents(summary.opening_balance_cents)} "
            f"+ net {format_cents(statement.computed_net_cents)} "
            f"= {format_cents(expected_close)}, "
            f"but statement closing is {format_cents(summary.closing_balance_cents)}"
        )

    if statement.computed_credits_cents != summary.total_credits_cents:
        raise ReconciliationError(
            f"credit total failed for {statement.account_id}: "
            f"parsed {format_cents(statement.computed_credits_cents)} "
            f"vs stated {format_cents(summary.total_credits_cents)}"
        )

    if statement.computed_debits_cents != summary.total_debits_cents:
        raise ReconciliationError(
            f"debit total failed for {statement.account_id}: "
            f"parsed {format_cents(statement.computed_debits_cents)} "
            f"vs stated {format_cents(summary.total_debits_cents)}"
        )


def extract(extractor: StatementExtractor, text: str) -> Statement:
    """Parse, then reconcile. The reconciled Statement is the only valid output."""
    statement = extractor.parse(text)
    reconcile(statement)
    return statement
