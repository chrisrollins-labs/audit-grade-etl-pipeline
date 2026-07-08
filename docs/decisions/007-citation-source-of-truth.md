# 007 — Verify citations against a locked source of truth

**Status:** Accepted

## Context

A generated summary or memo asserts facts — balances, totals, dates. If those
assertions drift from the underlying data, the document is worse than useless;
it is a liability. Proofreading by eye does not scale and does not catch a number
that was correct last week.

## Decision

Facts are marked in a document as `[[key=value]]` and checked against a locked
JSON registry that is the single source of truth. Each claim is verified
(value matches), a mismatch (value differs — the dangerous case), or unknown
(key absent from the registry). The registry is authoritative; the document is
checked against it, never the reverse.

## Consequences

- A stale or wrong number in a document is caught mechanically before it ships.
- The registry becomes the one place a fact is defined, so updating a fact is a
  single edit that every document is re-checked against.
- Claims must be marked to be checked; an unmarked assertion is not verified,
  which is a documented limitation, not a silent pass.
