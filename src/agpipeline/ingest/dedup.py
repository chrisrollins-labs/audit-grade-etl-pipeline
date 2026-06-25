"""Content hashing for idempotent ingestion.

A source file is identified by the SHA-256 of its bytes, not its name or path.
That is what lets a file be dropped into the pipeline any number of times and
processed exactly once — the hash is the idempotency key.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK = 1 << 20  # 1 MiB


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()
