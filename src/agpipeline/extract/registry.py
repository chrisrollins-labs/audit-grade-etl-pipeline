"""Extractor dispatch. New institutions register here; nothing else changes.

The registry sniffs a document against each registered extractor and routes it
to the first that claims it. This is the dispatcher pattern that lets a corpus
of heterogeneous statements be processed by one entry point.
"""

from __future__ import annotations

from agpipeline.extract.base import ExtractionError, StatementExtractor, extract
from agpipeline.extract.demo_bank import DemoBankCheckingExtractor
from agpipeline.extract.generic_csv import GenericCsvExtractor
from agpipeline.extract.meridian_savings import MeridianSavingsExtractor
from agpipeline.ledger.models import Statement


class ExtractorRegistry:
    def __init__(self) -> None:
        self._extractors: list[StatementExtractor] = []

    def register(self, extractor: StatementExtractor) -> None:
        self._extractors.append(extractor)

    def sniff(self, text: str) -> StatementExtractor:
        for extractor in self._extractors:
            if extractor.matches(text):
                return extractor
        raise ExtractionError("no registered extractor matched the document")

    def extract(self, text: str) -> Statement:
        """Route to the matching extractor, parse, and reconcile."""
        return extract(self.sniff(text), text)


def default_registry() -> ExtractorRegistry:
    registry = ExtractorRegistry()
    registry.register(DemoBankCheckingExtractor())
    registry.register(MeridianSavingsExtractor())
    registry.register(GenericCsvExtractor())
    return registry
