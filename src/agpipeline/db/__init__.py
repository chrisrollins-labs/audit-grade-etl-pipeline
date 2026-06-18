"""SQLite persistence: a typed connection helper and an idempotent, versioned
migration runner. Migrations are the single source of schema truth."""

from agpipeline.db.connection import connect
from agpipeline.db.migrations import MIGRATIONS, applied_versions, migrate

__all__ = ["MIGRATIONS", "applied_versions", "connect", "migrate"]
