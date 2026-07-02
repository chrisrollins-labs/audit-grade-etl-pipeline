"""Verify a document's claims against a locked source-of-truth registry.

A generated report should never assert a fact the underlying data does not
support. Claims are marked in the document as ``[[key=value]]`` and checked
against a locked JSON registry: a claim whose value matches is verified, a claim
whose value differs is a mismatch (the dangerous case), and a claim whose key is
absent from the registry is unknown. The registry is the single source of truth;
the document is checked against it, never the reverse.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

CLAIM_MARKER = re.compile(r"\[\[([\w.:\-]+)=([^\]]+)\]\]")


@dataclass(frozen=True)
class Claim:
    key: str
    value: str


@dataclass
class CiteCheckResult:
    verified: list[str] = field(default_factory=list)
    mismatched: list[tuple[str, str, str]] = field(default_factory=list)  # key, claimed, expected
    unknown: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.mismatched and not self.unknown


def extract_claims(text: str) -> list[Claim]:
    return [Claim(m.group(1), m.group(2).strip()) for m in CLAIM_MARKER.finditer(text)]


def verify_claims(claims: list[Claim], registry: dict[str, str]) -> CiteCheckResult:
    result = CiteCheckResult()
    for claim in claims:
        if claim.key not in registry:
            result.unknown.append(claim.key)
        elif str(registry[claim.key]).strip() == claim.value:
            result.verified.append(claim.key)
        else:
            result.mismatched.append((claim.key, claim.value, str(registry[claim.key])))
    return result


def verify_document(text: str, registry: dict[str, str]) -> CiteCheckResult:
    return verify_claims(extract_claims(text), registry)
