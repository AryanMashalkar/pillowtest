"""API-only settings."""

import os


def cors_origins() -> list[str]:
    """Comma separated PILLOWTEST_CORS_ORIGINS; no cross-origin access by default."""
    raw = os.environ.get("PILLOWTEST_CORS_ORIGINS", "")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]
