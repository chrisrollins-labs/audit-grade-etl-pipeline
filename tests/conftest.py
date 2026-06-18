from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from agpipeline.db import connect, migrate

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
STATEMENTS = EXAMPLES / "sample-statements"


@pytest.fixture
def demobank_text() -> str:
    return (STATEMENTS / "demobank_checking_2026-01.txt").read_text()


@pytest.fixture
def meridian_text() -> str:
    return (STATEMENTS / "meridian_savings_2026-02.txt").read_text()


@pytest.fixture
def csv_text() -> str:
    return (STATEMENTS / "openledger_export_2026-03.csv").read_text()


@pytest.fixture
def db() -> Iterator[sqlite3.Connection]:
    conn = connect(":memory:")
    migrate(conn)
    yield conn
    conn.close()
