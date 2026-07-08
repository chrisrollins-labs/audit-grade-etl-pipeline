# The pipeline, stage by stage

## 1. Extract

A document enters the `ExtractorRegistry`, which sniffs it against each
registered parser and dispatches to the first match. The chosen
`StatementExtractor` parses this institution's specific layout into a
`Statement`. Three parsers ship as references — a pipe-delimited bank layout, a
labeled-column savings layout with accounting negatives, and a metadata-headed
CSV export — precisely because they are *different*, to show the interface
absorbing that difference.

## 2. Reconcile (the gate)

`reconcile(statement)` runs three exact checks:

- opening balance + net of parsed transactions = closing balance,
- sum of positive amounts = stated credit total,
- sum of negative amounts = stated debit total.

Any mismatch raises `ReconciliationError`. No un-reconciled statement proceeds.

## 3. Ingest

`ingest_statement` hashes the source bytes (SHA-256). If that hash is already in
`ingestion_log` for the loader, the file is skipped. Otherwise the account,
statement, and transactions load in a single transaction and the hash is
recorded. Re-running is safe.

## 4. Categorize

`categorize_transactions` classifies each row with the ordered rule engine,
stamps the classifier version, and applies the two protections: locked rows are
skipped, and a real category is never downgraded to `Uncategorized`. It returns
counts of what it did.

## 5. Deliver

`build_workbook` writes a transactions sheet and a category-summary sheet whose
totals are live cross-sheet `SUMIF` formulas — the deliverable recomputes if a
reviewer edits a row. Separately, `reconcile_ledgers` matches two independent
records of the same events (a bank ledger and a bookkeeping register) and reports
exactly what is unmatched on each side.

## Running it

```bash
agpipe migrate    --db case.db
agpipe ingest     --db case.db statements/*.txt   # --dry-run to validate first
agpipe categorize --db case.db
agpipe report     --db case.db --out ledger.xlsx
```
