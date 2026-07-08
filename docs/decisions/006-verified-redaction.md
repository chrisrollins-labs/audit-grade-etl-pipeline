# 006 — Redaction with a verification self-test

**Status:** Accepted

## Context

Redaction that is not verified is a liability: a missed account number or SSN in
a produced document is exactly the failure redaction exists to prevent. And
redaction policy varies by matter, so it should be configuration, not code.

## Decision

Redaction rules are data (a JSON config of named patterns and replacements).
Redaction returns a manifest of exactly what was removed. And the redactor ships
a self-test that builds a synthetic document containing tokens that must be
removed and tokens that must be preserved, redacts it, and asserts the outcome —
raising if a sensitive token survives or a safe token is destroyed. A real run
runs the self-test first.

## Consequences

- A redaction config that fails to cover a sensitive class is caught by the
  self-test before it touches a real document.
- The manifest makes redaction auditable: you can prove what was removed.
- This operates on extracted text; the same rules drive a true-PDF redactor at
  the edge (PyMuPDF `add_redact_annot` / `apply_redactions`, which removes the
  underlying glyphs rather than drawing a box). That boundary is documented so
  the text pipeline stays deterministic and testable.
