import pytest

from agpipeline.ledger.money import MoneyParseError, format_cents, parse_money


@pytest.mark.parametrize(
    ("raw", "cents"),
    [
        ("$1,000.00", 100000),
        ("1000", 100000),
        ("-$1,750.00", -175000),
        ("($500.00)", -50000),
        ("+25.5", 2550),
        ("0.09", 9),
    ],
)
def test_parse_money(raw: str, cents: int) -> None:
    assert parse_money(raw) == cents


@pytest.mark.parametrize("bad", ["", "abc", "$1.234", "1.2.3", "12.34.56"])
def test_parse_money_rejects_garbage(bad: str) -> None:
    with pytest.raises(MoneyParseError):
        parse_money(bad)


@pytest.mark.parametrize(("cents", "text"), [(100000, "1000.00"), (-50000, "-500.00"), (9, "0.09")])
def test_format_cents(cents: int, text: str) -> None:
    assert format_cents(cents) == text


def test_parse_is_inverse_of_format() -> None:
    for cents in (-123456, 0, 1, 99, 100, 250050):
        assert parse_money(format_cents(cents)) == cents
