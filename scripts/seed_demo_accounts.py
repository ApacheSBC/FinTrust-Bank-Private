#!/usr/bin/env python3
"""Explicit local-only seeding; no hardcoded passwords or logged secrets."""
import getpass
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.app import create_app
from app.models.store import seed_demo


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Run interactively in a terminal to set demo passwords.")
    password = getpass.getpass("Choose a unique demo-only student password (16+ characters): ")
    confirmation = getpass.getpass("Confirm student password: ")
    if password != confirmation or not 16 <= len(password) <= 1024:
        raise SystemExit("Passwords must match and be 16–1024 characters.")
    # Recipient accounts do not require interactive login in the demonstration.
    passwords = {"student": password, "alice": secrets.token_urlsafe(32), "bob": secrets.token_urlsafe(32)}
    with create_app().app_context():
        created = seed_demo(passwords)
    print("Demo accounts seeded. Log in as student with your chosen password." if created
          else "Existing accounts unchanged. Use another FINTRUST_DB_DIR for a fresh demo.")


if __name__ == "__main__":
    main()
