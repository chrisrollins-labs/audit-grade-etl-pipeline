import json
from pathlib import Path

import pytest

from agpipeline.redact import (
    SelfTestError,
    redact_text,
    rules_from_config,
    run_self_test,
)

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_default_redaction_removes_sensitive_tokens() -> None:
    doc = "SSN 123-45-6789, acct 1234567890123, mail a@b.com, tel 512-555-0100, keep Acme LLC"
    result = redact_text(doc)
    for token in ("123-45-6789", "1234567890123", "a@b.com", "512-555-0100"):
        assert token not in result.text
    assert "Acme LLC" in result.text
    assert result.count == 4


def test_self_test_passes_with_default_rules() -> None:
    run_self_test()  # must not raise


def test_self_test_fails_when_rules_miss_a_sensitive_class() -> None:
    # Drop a sensitive class from an otherwise-complete config: the self-test
    # must catch the gap rather than let that class through.
    config = json.loads((EXAMPLES / "redaction-config.json").read_text())
    config["rules"] = [rule for rule in config["rules"] if rule["name"] != "phone"]
    rules = rules_from_config(config)
    with pytest.raises(SelfTestError):
        run_self_test(rules)


def test_manifest_records_each_removal() -> None:
    result = redact_text("a@b.com and c@d.com")
    assert result.count == 2
    assert all(entry[0] == "email" for entry in result.manifest)
