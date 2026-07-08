# 004 — SHA-256 content keying for idempotent ingestion

**Status:** Accepted

## Context

Evidence arrives incrementally and messily: the same file shows up twice under
different names, a folder is re-processed, a supplemental production overlaps an
earlier one. Ingestion keyed by filename or path double-loads; keyed by nothing,
it duplicates on every run.

## Decision

A source file is identified by the SHA-256 of its bytes, recorded in
`ingestion_log` alongside the loader that processed it. A file already logged
for a loader is skipped; a new file loads its account, statement, and
transactions in a single transaction and records the hash.

## Consequences

- Re-running the pipeline over a growing corpus is safe and cheap: each file is
  processed exactly once, ever.
- Renames and re-drops are harmless, because identity is content, not location.
- A genuinely changed file is a new hash and loads as new — which is correct,
  and paired with the statement's unique period key to avoid silent duplicates.
