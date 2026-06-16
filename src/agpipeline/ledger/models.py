"""The data extraction produces and reconciliation verifies.

Amounts are signed integer cents: credits and deposits are positive, debits and
charges are negative. That single convention makes the balance identity a plain
sum, which is what the reconciliation gate checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Transaction:
    """One posted line on a statement."""

    date: str  # ISO yyyy-mm-dd
    description: str
    amount_cents: int  # signed: credit/deposit > 0, debit/charge < 0
    category: str | None = None


@dataclass(frozen=True)
class StatementSummary:
    """The statement's own stated totals — the ground truth to reconcile against."""

    opening_balance_cents: int
    closing_balance_cents: int
    total_credits_cents: int
    total_debits_cents: int  # stored as a negative number


@dataclass
class Statement:
    """A single account statement for one period."""

    institution: str
    account_id: str
    period_start: str
    period_end: str
    summary: StatementSummary
    transactions: list[Transaction] = field(default_factory=list)

    @property
    def computed_net_cents(self) -> int:
        """Net change implied by the parsed transactions."""
        return sum(t.amount_cents for t in self.transactions)

    @property
    def computed_credits_cents(self) -> int:
        return sum(t.amount_cents for t in self.transactions if t.amount_cents > 0)

    @property
    def computed_debits_cents(self) -> int:
        return sum(t.amount_cents for t in self.transactions if t.amount_cents < 0)
