# Contributing

A reference implementation maintained as a portfolio project, built to be
contributed to. The conventions are part of what it demonstrates.

## Ground rules

- **One concern per pull request** — code plus its tests plus any doc update,
  green in CI, reviewable in one sitting.
- **No real data.** Every fixture and example is synthetic. A contribution that
  introduces real financial data or PII is rejected.
- **Determinism.** No test may depend on the network, the clock, or randomness.
  Money is integer cents; reconciliation is exact.
- **Decisions get recorded.** A non-obvious architectural choice gets an ADR in
  `docs/decisions/` using Context / Decision / Consequences.

## Local checks

```bash
pip install -e ".[dev]"
ruff check .
mypy
pytest
```

All three run in CI and must pass before merge.

## Commit style

Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `ci:`),
imperative subject under ~72 characters.
