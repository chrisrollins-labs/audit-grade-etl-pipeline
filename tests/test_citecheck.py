from agpipeline.citecheck import verify_document

REGISTRY = {
    "chk.closing_balance": "1250.00",
    "chk.total_deposits": "2000.00",
}


def test_verified_claim() -> None:
    result = verify_document("Closing was [[chk.closing_balance=1250.00]].", REGISTRY)
    assert result.ok
    assert result.verified == ["chk.closing_balance"]


def test_mismatched_claim_is_flagged() -> None:
    result = verify_document("Closing was [[chk.closing_balance=9999.99]].", REGISTRY)
    assert not result.ok
    assert result.mismatched == [("chk.closing_balance", "9999.99", "1250.00")]


def test_unknown_key_is_flagged() -> None:
    result = verify_document("Mystery [[chk.unknown_field=1.00]].", REGISTRY)
    assert not result.ok
    assert result.unknown == ["chk.unknown_field"]


def test_multiple_claims() -> None:
    text = "A [[chk.closing_balance=1250.00]] and B [[chk.total_deposits=2000.00]]."
    result = verify_document(text, REGISTRY)
    assert result.ok
    assert len(result.verified) == 2
