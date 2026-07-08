# 002 — One extractor interface, and reconciliation as a gate

**Status:** Accepted

## Context

Every institution formats statements differently, so extraction cannot be one
parser. But heterogeneous parsers create a trust problem: how do you know a
newly written parser is correct on a document you have never seen?

## Decision

Each institution implements one interface, `StatementExtractor`, and every
parser's output passes through a single reconciliation gate before it is
considered valid. The gate enforces three exact checks: the balance identity
(opening + net = closing), the credit total, and the debit total. A registry
sniffs each document and dispatches it to the matching parser. Extraction is
"parse, then reconcile" — the reconciled statement is the only valid output.

## Consequences

- A parser bug cannot load wrong data; it fails loudly on the specific check it
  broke, which is also a precise debugging signal.
- Adding an institution is implementing the interface and registering it; the
  gate and dispatch are unchanged.
- Parsers are held to a real correctness bar, so they can be trusted on unseen
  statements of a format they claim to handle.
