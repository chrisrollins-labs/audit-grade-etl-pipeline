# 008 — Deterministic, offline, synthetic-data tests

**Status:** Accepted

## Context

A pipeline whose correctness is the whole point needs tests that are themselves
trustworthy. Tests that hit a network, read a clock, or use randomness are flaky
and non-reproducible — the opposite of what this system is for. And tests must
never contain real financial data.

## Decision

Every test is deterministic and offline. Money is integer cents, so equality is
exact. Reconciliation fixtures tie out by construction. All example and fixture
data is synthetic and invented. The suite runs with no network, no clock
dependence, and no randomness, across Python 3.10–3.12 in CI.

## Consequences

- A failing test means a real defect, not an environment hiccup, so failures are
  worth acting on.
- The suite is fast and runs anywhere, including CI with no secrets.
- Synthetic fixtures keep the repository safe to publish, and force the examples
  to demonstrate the patterns rather than lean on real-world messiness.
