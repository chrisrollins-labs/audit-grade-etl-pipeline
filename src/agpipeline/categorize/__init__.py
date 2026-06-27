"""Versioned, rule-based transaction categorization with manual-override and
no-downgrade protections."""

from agpipeline.categorize.engine import (
    CategorizeStats,
    categorize_transactions,
    classify,
)
from agpipeline.categorize.rules import DEFAULT_RULES, UNCATEGORIZED, Rule
from agpipeline.categorize.version import CLASSIFIER_VERSION

__all__ = [
    "CLASSIFIER_VERSION",
    "DEFAULT_RULES",
    "UNCATEGORIZED",
    "CategorizeStats",
    "Rule",
    "categorize_transactions",
    "classify",
]
