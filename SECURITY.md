# Security

This is a reference implementation. It processes financial documents, so it is
built to the standards that kind of work demands, and everything it ships is
synthetic.

## No real data, ever

Every statement, account number, name, and dollar figure in this repository is
invented. There is no real financial data, no personally identifiable
information, and nothing traceable to any real person or institution. The
`examples/` corpus exists only to exercise the pipeline.

## Handling sensitive data (the patterns this repo demonstrates)

- **Redaction is verifiable, not hopeful.** The redactor ships with a self-test
  that builds a synthetic document, redacts it, and asserts the sensitive
  tokens are gone and the preserved tokens remain (`agpipeline.redact`).
- **Integrity is cryptographic.** Ingestion keys every source file by SHA-256,
  so a file is processed once and re-runs are idempotent
  (`agpipeline.ingest.dedup`).
- **Provenance is preserved.** Categorization output is versioned, and manual
  overrides are protected from being clobbered by automated re-runs
  (`agpipeline.categorize`).

## Secrets

No secrets are required or stored. Any real deployment would source credentials
from the environment, never the repository.
