"""Loopback-only training configuration; no built-in credentials."""
from datetime import timedelta
import os
from pathlib import Path
import secrets


def get_config():
    key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    if len(key) < 32:
        raise RuntimeError("SECRET_KEY must be at least 32 characters.")
    base = Path(os.environ.get("FINTRUST_DB_DIR", Path(__file__).resolve().parents[1]))
    return {
        "SECRET_KEY": key,
        "DATABASE": str(base / "instance" / "fintrust.sqlite"),
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": os.environ.get("HTTPS") == "1",
        "PERMANENT_SESSION_LIFETIME": timedelta(minutes=30),
        "MAX_CONTENT_LENGTH": 16 * 1024,
        "DEBUG": False,
    }
