"""Statement extraction: institution-specific parsers behind one interface and
one penny-exact reconciliation gate, with registry-based dispatch."""

from agpipeline.extract.base import (
    ExtractionError,
    ReconciliationError,
    StatementExtractor,
    extract,
    reconcile,
)
from agpipeline.extract.registry import ExtractorRegistry, default_registry

__all__ = [
    "ExtractionError",
    "ExtractorRegistry",
    "ReconciliationError",
    "StatementExtractor",
    "default_registry",
    "extract",
    "reconcile",
]
