# 005 — Versioned categorization that never destroys human work

**Status:** Accepted

## Context

Categorizing thousands of transactions is rule-driven, but rules evolve, and a
re-run must not undo the two things that make the output trustworthy: a human's
manual corrections, and a previously assigned real category.

## Decision

Categorization is an ordered, first-match-wins rule engine. Rules can be
account-aware (scoped to one account) and date-aware (a cutover before/after a
date), and each row is stamped with a classifier version. The database pass adds
two protections: a **manual lock** is never reclassified, and a **no-downgrade
guard** refuses to replace a real category with `Uncategorized`. A re-run reports
exactly how many rows it updated, protected, and left uncategorized.

## Consequences

- Re-running after a rules change is safe: human review survives, and nothing is
  silently downgraded.
- The classifier version makes a category attributable to a specific rule set,
  so a change is diffable rather than mysterious.
- The order of rules is load-bearing (specific above general), which is a
  deliberate, documented property of the rule list.
