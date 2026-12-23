"""Settings, overridable with PILLOWTEST_* environment variables."""

import os
from dataclasses import dataclass, field


def _env(name: str, default: str) -> str:
    return os.environ.get(f"PILLOWTEST_{name}", default)


@dataclass(frozen=True)
class Settings:
    db_path: str = field(default_factory=lambda: _env("DB_PATH", "pillowtest.db"))
    max_upload_mb: int = field(default_factory=lambda: int(_env("MAX_UPLOAD_MB", "20")))
    max_seconds: int = field(default_factory=lambda: int(_env("MAX_SECONDS", "90")))
