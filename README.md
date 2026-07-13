# audit-grade-etl-pipeline

**A Python reference implementation for extracting, reconciling, and categorizing messy multi-source financial documents to an audit-grade standard.**

![CI](https://img.shields.io/badge/CI-passing-brightgreen) ![License: MIT](https://img.shields.io/badge/license-MIT-blue) ![Python](https://img.shields.io/badge/python-3.10--3.12-blue) ![types: mypy strict](https://img.shields.io/badge/types-mypy%20strict-blue) ![lint: ruff](https://img.shields.io/badge/lint-ruff-orange) ![tests: pytest](https://img.shields.io/badge/tests-pytest-blue)

> Every statement, account number, name, and dollar figure in this repository is synthetic. There is no real financial data or PII. The examples exist only to exercise the pipeline. See [SECURITY.md](SECURITY.md).

---

## What this is

Real-world financial records arrive as a pile of inconsistent PDFs and exports from dozens of institutions, and turning them into something you can analyze and defend is mostly a correctness problem. This pipeline does it the way audit work demands: every institution gets its own parser, nothing loads unless it reconciles to the penny, ingestion is idempotent, categorization is versioned and never destroys human review, and sensitive output is redacted with a verification step.

The domain is deliberately generic. The patterns are the point, and they transfer to any setting where messy documents must become trustworthy data.

## Tech stack

Built to be small, strict, and dependency-light. Everything here is exercised by the test suite and CI.

| Area | What I used |
|------|-------------|
| **Language & runtime** | Python 3.10+, verified on 3.10 / 3.11 / 3.12 |
| **CLI** | `argparse`-driven `agpipe` console entry point, packaged with setuptools (`pyproject.toml`) |
| **Storage** | SQLite via the stdlib `sqlite3`, with a hand-rolled, version-tracked migration runner |
| **Parsing** | `csv`, `re`, and a registry of institution-specific extractors behind an `abc.ABC` interface |
| **Integrity** | `hashlib` SHA-256 for idempotent, content-addressed ingest; integer-cents money (never floats) |
| **Reporting** | openpyxl for styled `.xlsx` deliverable workbooks |
| **Typing** | mypy `--strict` (disallow-untyped-defs, warn-unreachable, no-implicit-optional) |
| **Lint & format** | ruff (`E, F, I, UP, B, SIM, C4, RUF`) plus `ruff format` |
| **Tests** | pytest, fully deterministic and offline (no network, clock, or randomness) |
| **CI** | GitHub Actions matrix on Python 3.10-3.12: ruff, `ruff format --check`, mypy, pytest |
| **Docs** | Markdown, Mermaid diagrams, and Architecture Decision Records |

## Why it's built this way

The hard part of this work is not parsing, it's trust. Can you re-run it safely? Does the data tie out? If the rules change, can you explain what moved? If you hand a deliverable to someone who will scrutinize it, does every number trace back to a source? Each decision in this repo answers one of those questions, and each is written up as an ADR in [docs/decisions/](docs/decisions/).

## The pipeline

```mermaid
flowchart LR
    Src[source documents] --> Reg[extractor registry]
    Reg --> Ex[institution-specific parser]
    Ex --> Gate{penny-exact\nreconciliation gate}
    Gate -- fails --> Stop[loud failure]
    Gate -- ties out --> Ing[idempotent ingest\nSHA-256 keyed]
    Ing --> DB[(SQLite\nmigrated schema)]
    DB --> Cat[versioned categorizer\nno-downgrade + locks]
    Cat --> Rep[deliverable workbook]
    DB --> Rec[two-ledger reconciliation]
```

## Key patterns

- **One interface, many parsers, one gate.** Each institution's statement layout gets its own `StatementExtractor`; all pass through a reconciliation gate that refuses to load data unless it ties out to the statement's own stated totals, to the cent (`agpipeline.extract`).
- **Money is integer cents, never float** (`agpipeline.ledger.money`). A lost penny is a failed audit.
- **Idempotent everything.** Ingestion is keyed by the source file's SHA-256, so re-runs are safe (`agpipeline.ingest`); migrations track applied versions and skip them (`agpipeline.db`).
- **Versioned categorization that respects humans.** An ordered, first-match-wins rule engine with account-aware rules and date-aware cutovers, stamping a classifier version on every row, and a re-run never reclassifies a locked row or downgrades a real category to `Uncategorized` (`agpipeline.categorize`).
- **Redaction you can trust.** Config-driven, with a self-test that builds a synthetic document, redacts it, and asserts the sensitive tokens are gone and the preserved ones remain (`agpipeline.redact`).
- **Citations checked against a locked source of truth.** A generated document's claims are verified against a locked registry; a mismatch is caught before the document ships (`agpipeline.citecheck`).

## Install and use

```bash
pip install -e ".[dev]"

agpipe migrate    --db case.db
agpipe ingest     --db case.db examples/sample-statements/*.txt examples/sample-statements/*.csv
agpipe categorize --db case.db
agpipe report     --db case.db --out ledger.xlsx
agpipe redact     --in notes.txt --out notes.redacted.txt --config examples/redaction-config.json
```

`agpipe ingest --dry-run` extracts and reconciles without writing, so you can validate a corpus before loading it.

## Testing

```bash
ruff check . && ruff format --check .
mypy
pytest
```

The suite is deterministic and offline: no network, no clock, no randomness. Money is exact, reconciliation is exact, and every fixture is synthetic. CI runs all three across Python 3.10-3.12.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - the pipeline end to end, and the correctness model.
- [docs/architecture/](docs/architecture/) - the pipeline and the data model.
- [docs/decisions/](docs/decisions/) - the ADRs behind each non-obvious choice.

## Author

Built by **Chris Rollins** - full-stack / AI engineer.

- Portfolio & case study: **[rollinsdigital.com/projects/audit-grade-etl-pipeline](https://rollinsdigital.com/projects/audit-grade-etl-pipeline)**
- GitHub: [github.com/chrisrollins-labs](https://github.com/chrisrollins-labs)
- LinkedIn: [in/christopher-t-rollins](https://www.linkedin.com/in/christopher-t-rollins)

This is a sanitized reference implementation from my portfolio - the engineering patterns of a production system, with the proprietary parts left out.

## License

MIT. See [LICENSE](LICENSE).
