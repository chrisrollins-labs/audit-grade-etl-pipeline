"""Config-driven text redaction with a verification self-test."""

from agpipeline.redact.redactor import (
    DEFAULT_RULES,
    RedactionResult,
    RedactionRule,
    SelfTestError,
    redact_text,
    rules_from_config,
    run_self_test,
)

__all__ = [
    "DEFAULT_RULES",
    "RedactionResult",
    "RedactionRule",
    "SelfTestError",
    "redact_text",
    "rules_from_config",
    "run_self_test",
]
