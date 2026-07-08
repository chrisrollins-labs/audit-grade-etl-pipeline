# 003 — Idempotent, versioned migrations as schema truth

**Status:** Accepted

## Context

The schema evolves as new institutions and enrichments are added. Ad hoc schema
edits drift between environments and leave no record of how the schema got to
its current shape.

## Decision

Schema changes are migrations with monotonic versions, applied in order and
recorded in `_schema_migrations`. The runner skips already-applied versions, so
`migrate` is safe to call on every startup. An operation may be a SQL string or
a Python callable — needed for genuinely idempotent DDL such as "add this column
only if it is missing", which SQLite cannot express in SQL alone. Each migration
runs in its own transaction.

## Consequences

- The migration list IS the schema; any database is a replay of the same ordered
  migrations.
- Re-running is a no-op, so startup and CI can always call it.
- A failed migration leaves the schema at the last cleanly applied version, not
  half-migrated.
