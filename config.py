"""Settings. Secrets come from the environment, never from this file."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

INSTANCE = Path(__file__).parent / "instance"


def database_path(demo: bool) -> Path:
    """The demo has its own file, so resetting it can never touch real records."""
    return INSTANCE / ("demo.db" if demo else "pegwell.db")


def secret_key(demo: bool) -> str:
    """The key that signs session cookies."""
    key = os.environ.get("PEGWELL_SECRET", "")
    if key:
        return key
    if demo:
        return secrets.token_hex(32)
    raise SystemExit(
        "Set PEGWELL_SECRET to a long random value before running without --demo.\n"
        'Make one with: python -c "import secrets; print(secrets.token_hex(32))"')
