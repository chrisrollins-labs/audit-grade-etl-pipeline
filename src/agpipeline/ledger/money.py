"""Money is integer cents, never float.

Floating point silently loses pennies, and in reconciliation work a lost penny
is a failed audit. Every amount in this system is an ``int`` number of cents;
parsing and formatting happen only at the edges.
"""

from __future__ import annotations

import re

_CLEAN = re.compile(r"[,$\s]")
_PAREN_NEGATIVE = re.compile(r"^\((.*)\)$")


class MoneyParseError(ValueError):
    """Raised when a string cannot be parsed as a money amount."""


def parse_money(raw: str) -> int:
    """Parse a money string into signed integer cents.

    Handles ``$``, thousands separators, a leading/trailing sign, and the
    accounting convention of parenthesized negatives, e.g. ``($1,234.56)`` ->
    ``-123456``. Rejects anything that is not a well-formed amount rather than
    guessing.
    """
    text = raw.strip()
    if not text:
        raise MoneyParseError("empty money string")

    negative = False
    paren = _PAREN_NEGATIVE.match(text)
    if paren:
        negative = True
        text = paren.group(1).strip()

    text = _CLEAN.sub("", text)
    if text.startswith("-"):
        negative = not negative
        text = text[1:]
    elif text.startswith("+"):
        text = text[1:]

    if not re.fullmatch(r"\d+(\.\d{1,2})?", text):
        raise MoneyParseError(f"not a money amount: {raw!r}")

    if "." in text:
        whole, frac = text.split(".")
        cents = int(whole) * 100 + int(frac.ljust(2, "0"))
    else:
        cents = int(text) * 100

    return -cents if negative else cents


def format_cents(cents: int) -> str:
    """Format signed integer cents as a plain ``-1234.56`` string (no symbol)."""
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole}.{frac:02d}"
