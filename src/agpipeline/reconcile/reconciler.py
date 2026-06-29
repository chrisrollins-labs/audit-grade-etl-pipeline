"""Reconcile two independent ledgers to the penny.

The classic forensic task: a bank's record of what happened and a bookkeeping
register that claims to describe the same events rarely agree line for line.
This matches entries on (date, amount) and reports exactly what is unmatched on
each side. The default tolerance is zero cents — an exact match or not a match.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


@dataclass(frozen=True)
class LedgerEntry:
    date: str
    amount_cents: int
    description: str
    ref: str = ""


@dataclass
class MatchResult:
    matched: list[tuple[LedgerEntry, LedgerEntry]] = field(default_factory=list)
    only_in_left: list[LedgerEntry] = field(default_factory=list)
    only_in_right: list[LedgerEntry] = field(default_factory=list)

    @property
    def is_balanced(self) -> bool:
        return not self.only_in_left and not self.only_in_right


def _key(entry: LedgerEntry, tolerance: int) -> tuple[str, int]:
    # With zero tolerance the amount is exact; with tolerance, bucket to the
    # nearest step so near-equal amounts land in the same bucket.
    amount = entry.amount_cents if tolerance == 0 else round(entry.amount_cents / (tolerance + 1))
    return (entry.date, amount)


def reconcile_ledgers(
    left: list[LedgerEntry],
    right: list[LedgerEntry],
    *,
    amount_tolerance_cents: int = 0,
) -> MatchResult:
    """Greedy one-to-one match on (date, amount). Unmatched entries are reported."""
    buckets: dict[tuple[str, int], list[LedgerEntry]] = defaultdict(list)
    for entry in right:
        buckets[_key(entry, amount_tolerance_cents)].append(entry)

    result = MatchResult()
    for entry in left:
        candidates = buckets.get(_key(entry, amount_tolerance_cents))
        if candidates:
            result.matched.append((entry, candidates.pop(0)))
        else:
            result.only_in_left.append(entry)

    for remaining in buckets.values():
        result.only_in_right.extend(remaining)

    # Stable ordering for deterministic output.
    result.only_in_right.sort(key=lambda e: (e.date, e.amount_cents, e.ref))
    return result
