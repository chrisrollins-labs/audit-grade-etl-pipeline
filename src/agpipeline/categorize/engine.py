"""The categorization engine.

Pure classification (``classify``) is first-match-wins over the ordered rules.
The database pass (``categorize_transactions``) adds two protections that keep
automated re-runs from destroying human work:

* **Manual-lock protection** — a row a human reviewed and locked is never
  reclassified.
* **No-downgrade guard** — a re-run that would replace a real category with
  ``Uncategorized`` keeps the existing category instead.

Both are counted and returned, so a re-run reports exactly what it did.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from agpipeline.categorize.rules import DEFAULT_RULES, UNCATEGORIZED, Rule
from agpipeline.categorize.version import CLASSIFIER_VERSION


def classify(
    description: str,
    *,
    account_key: str | None = None,
    date: str = "9999-12-31",
    rules: list[Rule] | None = None,
) -> str:
    """Return the category for a description; ``Uncategorized`` if nothing matches."""
    # `is None` on purpose: an explicitly empty rule list means "no rules",
    # not "fall back to the defaults".
    for rule in DEFAULT_RULES if rules is None else rules:
        if rule.applies_to(account_key=account_key, date=date) and rule.pattern.search(description):
            return rule.category
    return UNCATEGORIZED


@dataclass(frozen=True)
class CategorizeStats:
    updated: int = 0
    protected_locked: int = 0
    protected_no_downgrade: int = 0
    uncategorized: int = 0


def categorize_transactions(
    conn: sqlite3.Connection,
    rules: list[Rule] | None = None,
) -> CategorizeStats:
    """Classify every transaction, preserving locked rows and never downgrading."""
    rows = conn.execute(
        """
        SELECT t.id, t.description, t.posted_date, t.category, t.review_locked, s.account_key
        FROM transactions t
        JOIN statements s ON s.id = t.statement_id
        """
    ).fetchall()

    updated = protected_locked = protected_no_downgrade = uncategorized = 0

    with conn:
        for row in rows:
            if row["review_locked"]:
                protected_locked += 1
                continue

            new_category = classify(
                row["description"],
                account_key=row["account_key"],
                date=row["posted_date"],
                rules=rules,
            )

            existing = row["category"]
            if new_category == UNCATEGORIZED and existing is not None and existing != UNCATEGORIZED:
                protected_no_downgrade += 1
                continue

            if new_category == UNCATEGORIZED:
                uncategorized += 1

            conn.execute(
                "UPDATE transactions SET category = ?, classifier_version = ? WHERE id = ?",
                (new_category, CLASSIFIER_VERSION, row["id"]),
            )
            updated += 1

    return CategorizeStats(
        updated=updated,
        protected_locked=protected_locked,
        protected_no_downgrade=protected_no_downgrade,
        uncategorized=uncategorized,
    )
