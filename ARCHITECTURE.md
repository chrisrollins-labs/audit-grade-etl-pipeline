# Architecture

This system converts a pile of inconsistent financial documents into a
reconciled, categorized, queryable ledger, and it treats correctness as the
primary requirement rather than a feature. This document walks the pipeline and
the correctness model; each non-obvious choice has an ADR in
[docs/decisions/](docs/decisions/).

## The pipeline

```mermaid
flowchart TB
    subgraph Extract
      R[registry: sniff + dispatch] --> P[institution parser]
      P --> G{reconciliation gate}
    end
    subgraph Load
      G -- ties out --> I[idempotent ingest]
      I --> DB[(SQLite)]
    end
    subgraph Enrich
      DB --> C[versioned categorizer]
      C --> DB
    end
    subgraph Deliver
      DB --> W[workbook]
      DB --> X[two-ledger reconciliation]
    end
    G -- mismatch --> F[loud failure]
```

## Components

| Area | Module | Responsibility |
|---|---|---|
| Domain | `agpipeline.ledger` | Integer-cents money; the Statement/Transaction models |
| Extraction | `agpipeline.extract` | Per-institution parsers behind one interface + the reconciliation gate + registry dispatch |
| Persistence | `agpipeline.db` | Connection factory; idempotent, versioned migrations |
| Ingestion | `agpipeline.ingest` | SHA-256 content keying; single-transaction loads |
| Categorization | `agpipeline.categorize` | Versioned rule engine with account-aware and date-aware rules; no-downgrade and manual-lock protection |
| Reconciliation | `agpipeline.reconcile` | Match two independent ledgers to the penny |
| Redaction | `agpipeline.redact` | Config-driven redaction with a verification self-test |
| Cite-check | `agpipeline.citecheck` | Verify document claims against a locked source of truth |
| Reporting | `agpipeline.report` | Audit-ready workbook deliverables |
| CLI | `agpipeline.cli` | `migrate` / `ingest` / `categorize` / `report` / `redact` |

## The correctness model

Three ideas carry the weight.

**Reconciliation is a gate, not a report.** A parser is not allowed to produce a
loadable result unless the transactions it parsed reconcile to the statement's
own stated totals — the balance identity, the credit total, and the debit total,
all exact. A mismatch raises. This is what makes the pipeline trustworthy on
documents it has never seen: a parser bug surfaces as a loud failure on the
specific check it broke, not as quietly wrong data.

**Idempotence makes re-runs safe.** Ingestion is keyed by the SHA-256 of the
source bytes, so a file dropped in twice is processed once. Migrations record
applied versions and skip them. Categorization can be re-run at will because it
protects locked rows and never downgrades. You can always just run it again.

**Provenance is preserved.** Money stays in integer cents from parse to report.
Categorization stamps a classifier version on every row. Manual review is
recorded and protected. Deliverables recompute from the ledger rather than
hard-coding numbers. Every figure traces back.

## Text in, not PDFs in

Extractors operate on already-extracted text. Separating text extraction (a PDF
concern handled by `pdftotext` / `pdfplumber` / PyMuPDF at the edge) from
parsing (this codebase) keeps the parsers deterministic and unit-testable, and
lets the same parser handle a PDF, a copy-paste, or an export. The redactor is
documented against the same PyMuPDF true-redaction approach for the PDF edge.
