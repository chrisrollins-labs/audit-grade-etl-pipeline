"""Command-line entry point tying the pipeline together.

    agpipe migrate     --db case.db
    agpipe ingest      --db case.db statement1.txt statement2.txt [--dry-run]
    agpipe categorize  --db case.db
    agpipe report      --db case.db --out ledger.xlsx
    agpipe redact      --in doc.txt --out doc.redacted.txt [--config rules.json]

Every command is idempotent where it can be: migrate skips applied versions,
ingest skips already-seen files, categorize preserves locked and never
downgrades. ``--dry-run`` on ingest extracts and reconciles without writing.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agpipeline.categorize import categorize_transactions
from agpipeline.db import connect, migrate
from agpipeline.extract import default_registry, extract
from agpipeline.ingest import ingest_statement
from agpipeline.ledger.money import format_cents
from agpipeline.redact import redact_text, rules_from_config, run_self_test
from agpipeline.report import build_workbook


def _cmd_migrate(db: str) -> int:
    conn = connect(db)
    applied = migrate(conn)
    print(f"applied migrations: {applied or 'none (already current)'}")
    return 0


def _cmd_ingest(db: str, files: list[str], dry_run: bool) -> int:
    registry = default_registry()
    conn = None if dry_run else connect(db)
    if conn is not None:
        migrate(conn)

    for path_str in files:
        path = Path(path_str)
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        extractor = registry.sniff(text)
        statement = extract(extractor, text)  # parse + reconcile (raises on mismatch)

        if conn is None:
            net = format_cents(statement.computed_net_cents)
            print(
                f"[dry-run] {path.name}: {extractor.name} · {statement.account_id} · "
                f"{len(statement.transactions)} txns · net {net} · reconciled OK"
            )
            continue

        result = ingest_statement(
            conn,
            statement=statement,
            source_bytes=raw,
            source_name=path.name,
            loader_name=extractor.name,
        )
        print(f"{path.name}: {result.status} ({result.rows} rows)")
    return 0


def _cmd_categorize(db: str) -> int:
    conn = connect(db)
    stats = categorize_transactions(conn)
    print(
        f"categorized: updated={stats.updated} "
        f"locked={stats.protected_locked} "
        f"no_downgrade={stats.protected_no_downgrade} "
        f"uncategorized={stats.uncategorized}"
    )
    return 0


def _cmd_report(db: str, out: str) -> int:
    conn = connect(db)
    path = build_workbook(conn, out)
    print(f"wrote {path}")
    return 0


def _cmd_redact(input_path: str, output_path: str, config: str | None) -> int:
    rules = None
    if config is not None:
        rules = rules_from_config(json.loads(Path(config).read_text()))
    run_self_test(rules)  # never redact with an unverified redactor
    result = redact_text(Path(input_path).read_text(), rules)
    Path(output_path).write_text(result.text)
    print(f"redacted {result.count} spans -> {output_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agpipe", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_migrate = sub.add_parser("migrate", help="apply pending schema migrations")
    p_migrate.add_argument("--db", required=True)

    p_ingest = sub.add_parser("ingest", help="extract, reconcile, and load statements")
    p_ingest.add_argument("--db", required=True)
    p_ingest.add_argument("files", nargs="+")
    p_ingest.add_argument("--dry-run", action="store_true")

    p_categorize = sub.add_parser("categorize", help="classify transactions")
    p_categorize.add_argument("--db", required=True)

    p_report = sub.add_parser("report", help="write a deliverable workbook")
    p_report.add_argument("--db", required=True)
    p_report.add_argument("--out", required=True)

    p_redact = sub.add_parser("redact", help="redact a text document (self-tested)")
    p_redact.add_argument("--in", dest="input_path", required=True)
    p_redact.add_argument("--out", dest="output_path", required=True)
    p_redact.add_argument("--config", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "migrate":
        return _cmd_migrate(args.db)
    if args.command == "ingest":
        return _cmd_ingest(args.db, args.files, args.dry_run)
    if args.command == "categorize":
        return _cmd_categorize(args.db)
    if args.command == "report":
        return _cmd_report(args.db, args.out)
    if args.command == "redact":
        return _cmd_redact(args.input_path, args.output_path, args.config)
    return 1


if __name__ == "__main__":
    sys.exit(main())
