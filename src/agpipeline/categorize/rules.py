"""The rule set: ordered, first-match-wins.

Three properties make this more than a lookup table, and each is a real pattern
from production categorization work:

* **Account-aware rules** — a rule can be scoped to one account, so the same
  description means different things on different accounts.
* **Date-aware cutovers** — a rule can apply only before or only on/after a
  date, so a real-world change (a lease that switches landlords) is encoded
  once instead of hand-corrected forever.
* **Order is priority** — the first matching rule wins, so specific rules are
  placed above general ones.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

UNCATEGORIZED = "Uncategorized"


@dataclass(frozen=True)
class Rule:
    category: str
    pattern: re.Pattern[str]
    account_key: str | None = None
    on_or_after: str | None = None  # ISO date; applies to posted_date >= this
    before: str | None = None  # ISO date; applies to posted_date < this

    def applies_to(self, *, account_key: str | None, date: str) -> bool:
        if self.account_key is not None and self.account_key != account_key:
            return False
        if self.on_or_after is not None and date < self.on_or_after:
            return False
        return not (self.before is not None and date >= self.before)


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


# Ordered by priority: account-specific and date-scoped rules first, then
# general rules, then broad fallbacks.
DEFAULT_RULES: list[Rule] = [
    # Date-aware cutover: the same "RENT" description routes to different
    # landlords before and after a lease transition.
    Rule("Housing:Rent:PriorLease", _rx(r"\bRENT\b"), before="2026-02-01"),
    Rule("Housing:Rent:NewLease", _rx(r"\bRENT\b"), on_or_after="2026-02-01"),
    # Account-aware: on this specific account, transfers are internal.
    Rule("Transfers:Internal", _rx(r"\bTRANSFER\b"), account_key="MER-SAV-4400"),
    Rule("Income:Payroll", _rx(r"PAYROLL|DIRECT DEPOSIT")),
    Rule("Income:Interest", _rx(r"INTEREST")),
    Rule("Food:Groceries", _rx(r"GROCERY|MARKET|MART")),
    Rule("Food:Dining", _rx(r"COFFEE|CAFE|RESTAURANT|DINER")),
    Rule("Utilities", _rx(r"UTILITIES|ELECTRIC|WATER|GAS CO")),
    Rule("Cash:ATM", _rx(r"\bATM\b|CASH WITHDRAWAL")),
    Rule("Fees:Bank", _rx(r"\bFEE\b|SERVICE CHARGE")),
    Rule("Transfers:External", _rx(r"\bTRANSFER\b")),
]
