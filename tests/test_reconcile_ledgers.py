from agpipeline.reconcile import LedgerEntry, reconcile_ledgers


def test_fully_matched_ledgers_are_balanced() -> None:
    left = [
        LedgerEntry("2026-01-02", 5000, "DEPOSIT", "L1"),
        LedgerEntry("2026-01-10", -2000, "PAYMENT", "L2"),
    ]
    right = [
        LedgerEntry("2026-01-10", -2000, "check 118", "R1"),
        LedgerEntry("2026-01-02", 5000, "wire in", "R2"),
    ]
    result = reconcile_ledgers(left, right)
    assert result.is_balanced
    assert len(result.matched) == 2


def test_unmatched_entries_are_reported_on_each_side() -> None:
    left = [
        LedgerEntry("2026-01-02", 5000, "DEPOSIT", "L1"),
        LedgerEntry("2026-01-05", -100, "FEE", "L2"),
    ]
    right = [
        LedgerEntry("2026-01-02", 5000, "wire in", "R1"),
        LedgerEntry("2026-01-09", -300, "unknown", "R2"),
    ]
    result = reconcile_ledgers(left, right)
    assert not result.is_balanced
    assert [e.ref for e in result.only_in_left] == ["L2"]
    assert [e.ref for e in result.only_in_right] == ["R2"]


def test_duplicate_amounts_match_one_to_one() -> None:
    left = [LedgerEntry("2026-01-02", 5000, "a"), LedgerEntry("2026-01-02", 5000, "b")]
    right = [LedgerEntry("2026-01-02", 5000, "x")]
    result = reconcile_ledgers(left, right)
    assert len(result.matched) == 1
    assert len(result.only_in_left) == 1
