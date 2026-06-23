from agpipeline.extract import default_registry, extract
from agpipeline.extract.demo_bank import DemoBankCheckingExtractor
from agpipeline.extract.generic_csv import GenericCsvExtractor
from agpipeline.extract.meridian_savings import MeridianSavingsExtractor


def test_demobank_extracts_and_reconciles(demobank_text: str) -> None:
    statement = extract(DemoBankCheckingExtractor(), demobank_text)
    assert statement.institution == "DemoBank"
    assert statement.account_id == "DEMO-CHK-0001"
    assert len(statement.transactions) == 5
    assert statement.computed_net_cents == 25000  # +250.00
    assert statement.period_start == "2026-01-01"


def test_meridian_extracts_and_reconciles(meridian_text: str) -> None:
    statement = extract(MeridianSavingsExtractor(), meridian_text)
    assert statement.institution == "Meridian Savings"
    assert statement.account_id == "MER-SAV-4400"
    assert len(statement.transactions) == 3
    assert statement.transactions[1].amount_cents == -50000  # parenthesized negative
    assert statement.period_start == "2026-02-01"  # US date converted to ISO


def test_generic_csv_extracts_and_reconciles(csv_text: str) -> None:
    statement = extract(GenericCsvExtractor(), csv_text)
    assert statement.institution == "OpenLedger Export"
    assert statement.account_id == "GEN-1001"
    assert len(statement.transactions) == 2
    assert statement.summary.closing_balance_cents == 40000


def test_registry_routes_every_format(
    demobank_text: str, meridian_text: str, csv_text: str
) -> None:
    registry = default_registry()
    assert registry.extract(demobank_text).institution == "DemoBank"
    assert registry.extract(meridian_text).institution == "Meridian Savings"
    assert registry.extract(csv_text).institution == "OpenLedger Export"
