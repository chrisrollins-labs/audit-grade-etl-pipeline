"""Config-driven redaction with a verification self-test.

Redaction that is not verified is redaction you cannot trust. Rules are data
(so a matter's redaction policy is a config file, not code), redaction returns a
manifest of exactly what was removed, and the self-test proves the redactor
removes what it must while preserving what it must — by building a synthetic
document, redacting it, and asserting the outcome.

This operates on already-extracted text. In production the same rules drive a
true-PDF redactor (e.g. PyMuPDF ``add_redact_annot`` / ``apply_redactions``)
that removes the underlying glyphs, not just draws a box; see docs/decisions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class RedactionRule:
    name: str
    pattern: re.Pattern[str]
    replacement: str = "[REDACTED]"


@dataclass
class RedactionResult:
    text: str
    count: int = 0
    manifest: list[tuple[str, int, int]] = field(default_factory=list)  # (rule, start, end)


DEFAULT_RULES: list[RedactionRule] = [
    RedactionRule("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN]"),
    RedactionRule("account_number", re.compile(r"\b\d{8,17}\b"), "[ACCT]"),
    RedactionRule("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[EMAIL]"),
    RedactionRule("phone", re.compile(r"\b\d{3}[.\-\s]\d{3}[.\-\s]\d{4}\b"), "[PHONE]"),
]


def rules_from_config(config: dict[str, object]) -> list[RedactionRule]:
    """Build rules from a JSON-shaped config: {"rules": [{name, pattern, replacement?}]}."""
    raw = config.get("rules", [])
    if not isinstance(raw, list):
        raise ValueError("redaction config 'rules' must be a list")
    rules: list[RedactionRule] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("each redaction rule must be an object")
        rules.append(
            RedactionRule(
                name=str(item["name"]),
                pattern=re.compile(str(item["pattern"])),
                replacement=str(item.get("replacement", "[REDACTED]")),
            )
        )
    return rules


def redact_text(text: str, rules: list[RedactionRule] | None = None) -> RedactionResult:
    """Apply every rule, returning the redacted text and a manifest of removals."""
    active = rules or DEFAULT_RULES
    manifest: list[tuple[str, int, int]] = []
    count = 0
    out = text
    for rule in active:
        # Record spans against the current text, then substitute.
        for match in rule.pattern.finditer(out):
            manifest.append((rule.name, match.start(), match.end()))
            count += 1
        out = rule.pattern.sub(rule.replacement, out)
    return RedactionResult(text=out, count=count, manifest=manifest)


class SelfTestError(AssertionError):
    """The redaction self-test failed — the redactor is not safe to use."""


def run_self_test(rules: list[RedactionRule] | None = None) -> None:
    """Build a synthetic document, redact it, and assert the outcome.

    Raises SelfTestError on any failure. This is the gate a real run checks
    before touching a real document.
    """
    must_remove = ["123-45-6789", "test@example.com", "512-555-0100", "1234567890123"]
    must_keep = ["Acme Holdings LLC", "invoice #42", "2026-01-15"]
    doc = "Records for Acme Holdings LLC, invoice #42 dated 2026-01-15. " + " ".join(must_remove)

    result = redact_text(doc, rules)

    for token in must_remove:
        if token in result.text:
            raise SelfTestError(f"redaction left a sensitive token in place: {token!r}")
    for token in must_keep:
        if token not in result.text:
            raise SelfTestError(f"redaction removed a token it should have preserved: {token!r}")
    if result.count < len(must_remove):
        raise SelfTestError(
            f"expected at least {len(must_remove)} redactions, recorded {result.count}"
        )
