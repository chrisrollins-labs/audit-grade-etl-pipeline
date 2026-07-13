from pathlib import Path

from agpipeline.cli import main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
STATEMENTS = EXAMPLES / "sample-statements"
DEMOBANK = str(STATEMENTS / "demobank_checking_2026-01.txt")
MERIDIAN = str(STATEMENTS / "meridian_savings_2026-02.txt")
CSV = str(STATEMENTS / "openledger_export_2026-03.csv")
REDACTION_CONFIG = str(EXAMPLES / "redaction-config.json")


def test_end_to_end_pipeline(tmp_path: Path) -> None:
    db = str(tmp_path / "case.db")
    out = tmp_path / "ledger.xlsx"

    assert main(["migrate", "--db", db]) == 0
    assert main(["ingest", "--db", db, DEMOBANK, MERIDIAN, CSV]) == 0
    assert main(["categorize", "--db", db]) == 0
    assert main(["report", "--db", db, "--out", str(out)]) == 0
    assert out.exists()


def test_ingest_is_idempotent_via_cli(tmp_path: Path, capsys) -> None:
    db = str(tmp_path / "case.db")
    main(["migrate", "--db", db])
    main(["ingest", "--db", db, DEMOBANK])
    capsys.readouterr()
    main(["ingest", "--db", db, DEMOBANK])  # second time
    assert "skipped" in capsys.readouterr().out


def test_dry_run_does_not_create_a_database(tmp_path: Path) -> None:
    db = tmp_path / "should_not_exist.db"
    assert main(["ingest", "--db", str(db), "--dry-run", DEMOBANK]) == 0
    assert not db.exists()


def test_redact_cli_self_tests_and_writes(tmp_path: Path) -> None:
    src = tmp_path / "doc.txt"
    src.write_text("SSN 123-45-6789 and mail a@b.com, keep Acme LLC")
    out = tmp_path / "doc.redacted.txt"
    assert main(["redact", "--in", str(src), "--out", str(out)]) == 0
    text = out.read_text()
    assert "123-45-6789" not in text
    assert "Acme LLC" in text


def test_redact_cli_with_shipped_example_config(tmp_path: Path) -> None:
    # The example config must be complete enough to pass the redactor's self-test,
    # so the exact command documented in the README runs without raising.
    src = tmp_path / "notes.txt"
    src.write_text(
        "SSN 123-45-6789, acct 1234567890123, mail a@b.com, tel 512-555-0100, keep Acme LLC"
    )
    out = tmp_path / "notes.redacted.txt"
    assert main(["redact", "--in", str(src), "--out", str(out), "--config", REDACTION_CONFIG]) == 0
    text = out.read_text()
    for token in ("123-45-6789", "1234567890123", "a@b.com", "512-555-0100"):
        assert token not in text
    assert "Acme LLC" in text
