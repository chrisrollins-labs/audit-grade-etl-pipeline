"""Citation verification against a locked source-of-truth registry."""

from agpipeline.citecheck.registry import (
    CiteCheckResult,
    Claim,
    extract_claims,
    verify_claims,
    verify_document,
)

__all__ = [
    "CiteCheckResult",
    "Claim",
    "extract_claims",
    "verify_claims",
    "verify_document",
]
