# 001 — Money is integer cents, never float

**Status:** Accepted

## Context

Financial reconciliation is exact by definition: a total either ties to the
penny or it does not. Floating-point arithmetic cannot represent most decimal
amounts exactly, so sums drift by fractions of a cent and an exact comparison
becomes unreliable.

## Decision

Every monetary amount in the system is an ``int`` number of cents. Parsing from
text and formatting for display happen only at the edges (`agpipeline.ledger.money`);
nothing in between ever holds a float dollar amount.

## Consequences

- Sums and equality are exact, so the reconciliation gate can demand a
  zero-cent difference and mean it.
- Parsing rejects malformed amounts rather than guessing, and handles the
  accounting conventions (``$``, thousands separators, parenthesized negatives).
- Display formatting is a deliberate edge concern; the workbook shows dollars,
  but the database and all logic stay in cents.
