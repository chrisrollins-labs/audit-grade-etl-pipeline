# Data model

Schema lives only in `agpipeline.db.migrations` (ADR-003). Amounts are integer
cents everywhere (ADR-001).

## Tables

| Table | Purpose |
|---|---|
| `accounts` | One row per account, keyed by a stable `account_key` |
| `statements` | One statement period per account, with opening/closing balances and the source file's SHA-256; unique on (account, period) |
| `transactions` | Posted lines; signed `amount_cents`, `category`, `classifier_version`, plus `review_locked` / `reviewed_by` for manual protection |
| `transaction_enrichment` | Optional per-transaction merchant/note enrichment |
| `ingestion_log` | The idempotency ledger: (loader, source SHA-256) processed once |
| `_schema_migrations` | Applied migration versions |

```mermaid
erDiagram
    accounts ||--o{ statements : "has"
    statements ||--o{ transactions : "contains"
    transactions ||--o| transaction_enrichment : "enriched by"
```

## Sign convention

Signed integer cents: credits and deposits positive, debits and charges
negative. That single convention makes the balance identity a plain sum, which
is exactly what the reconciliation gate checks. Liability accounts (credit cards)
invert the convention at the parser edge so the same identity holds.

## Manual-override columns

`review_locked` and `reviewed_by` exist so a human's judgment survives automated
re-runs (ADR-005). A locked row is never reclassified, and the reviewer is
recorded for provenance.
