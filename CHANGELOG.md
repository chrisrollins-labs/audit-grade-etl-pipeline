# Changelog

All notable changes to this reference implementation are documented here. The
format follows [Keep a Changelog](https://keepachangelog.com/), and the project
uses Conventional Commits.

## [0.1.0]

Initial reference implementation.

### Domain
- Integer-cents money with edge-only parse/format (ADR-001).
- Statement / Transaction / StatementSummary models.

### Extraction
- `StatementExtractor` interface with three reference parsers (pipe-delimited
  bank, labeled savings, CSV export).
- Penny-exact reconciliation gate: balance identity, credit total, debit total
  (ADR-002).
- Registry sniff-and-dispatch.

### Persistence
- Idempotent, versioned migrations with callable operations for guarded DDL
  (ADR-003).

### Ingestion
- SHA-256 content keying for idempotent, single-transaction loads (ADR-004).

### Categorization
- Ordered rule engine with account-aware and date-aware rules, a stamped
  classifier version, manual-lock protection, and a no-downgrade guard (ADR-005).

### Reconciliation
- Two-ledger penny-exact matching with unmatched-entry reporting.

### Redaction
- Config-driven redaction with a verification self-test (ADR-006).

### Cite-check
- Claim verification against a locked source-of-truth registry (ADR-007).

### Reporting + CLI
- Audit-ready workbook with live cross-sheet summary formulas.
- `agpipe` CLI: migrate, ingest (with dry-run), categorize, report, redact.

### Tooling
- ruff, mypy (strict), pytest; deterministic offline suite (50 tests) across
  Python 3.10–3.12 (ADR-008).
