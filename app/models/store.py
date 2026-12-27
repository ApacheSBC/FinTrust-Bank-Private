"""SQLite storage for fictional accounts; money represented in integer pence."""
import re
import sqlite3
from pathlib import Path

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

MAX_PENCE = 2**63 - 1
_AMOUNT = re.compile(r"[0-9]{1,19}(?:\.[0-9]{1,2})?")


def parse_amount(value: str) -> int:
    """Parse pounds without floating point, rounding or scientific notation."""
    if not isinstance(value, str) or not _AMOUNT.fullmatch(value):
        raise ValueError("Enter a positive amount with up to two decimal places.")
    pounds, _, fraction = value.partition(".")
    amount = int(pounds) * 100 + int(fraction.ljust(2, "0"))
    if not 0 < amount <= MAX_PENCE:
        raise ValueError("Enter a positive amount within the supported range.")
    return amount


def format_pounds(pence: int) -> str:
    pounds, pennies = divmod(pence, 100)
    return f"{pounds:,}.{pennies:02d}"


def _get_conn():
    path = Path(current_app.config["DATABASE"])
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=5)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the integer-pence schema. Never silently migrate legacy balances."""
    conn = _get_conn()
    try:
        # Legacy REAL-valued tables are not reinterpreted or modified.
        for query, expected in (("PRAGMA table_info(accounts)", "balance_pence"),
                                ("PRAGMA table_info(transfers)", "amount_pence")):
            columns = conn.execute(query).fetchall()
            if columns and expected not in {col[1] for col in columns}:
                raise RuntimeError("Legacy demo database detected. Use a new FINTRUST_DB_DIR; existing data is unchanged.")
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY NOT NULL,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY NOT NULL REFERENCES users(username),
                balance_pence INTEGER NOT NULL CHECK(
                    typeof(balance_pence) = 'integer' AND balance_pence >= 0
                )
            );
            CREATE TABLE IF NOT EXISTS transfers (
                id INTEGER PRIMARY KEY,
                from_user TEXT NOT NULL REFERENCES accounts(username),
                to_user TEXT NOT NULL REFERENCES accounts(username),
                amount_pence INTEGER NOT NULL CHECK(
                    typeof(amount_pence) = 'integer' AND amount_pence > 0
                ),
                CHECK(from_user <> to_user)
            );
        """)
        conn.commit()
    finally:
        conn.close()


def seed_demo(passwords: dict[str, str]) -> bool:
    """Explicitly provision fictional accounts; never overwrite existing records."""
    balances = {"student": 100_000, "alice": 50_000, "bob": 25_000}
    if set(passwords) != set(balances) or any(not isinstance(p, str) or not 16 <= len(p) <= 1024 for p in passwords.values()):
        raise ValueError("Provide a password of 16–1024 characters for every demo user.")
    if len(set(passwords.values())) != len(balances):
        raise ValueError("Demo passwords must be distinct.")
    hashes = {name: generate_password_hash(passwords[name], method="scrypt") for name in balances}
    conn = _get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]:
            conn.rollback()
            return False
        for name, pence in balances.items():
            conn.execute("INSERT INTO users VALUES (?, ?)", (name, hashes[name]))
            conn.execute("INSERT INTO accounts VALUES (?, ?)", (name, pence))
        conn.commit()
        return True
    finally:
        conn.close()


def verify_user(username: str, password: str) -> bool:
    conn = _get_conn()
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE username = ?", (username,)).fetchone()
        return bool(row and check_password_hash(row[0], password))
    finally:
        conn.close()


def get_balance(username: str) -> int | None:
    conn = _get_conn()
    try:
        row = conn.execute("SELECT balance_pence FROM accounts WHERE username = ?", (username,)).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_history(username: str):
    """Return only the signed-in account's most recent transfers."""
    conn = _get_conn()
    try:
        return conn.execute(
            "SELECT from_user, to_user, amount_pence FROM transfers "
            "WHERE from_user = ? OR to_user = ? ORDER BY id DESC LIMIT 20",
            (username, username),
        ).fetchall()
    finally:
        conn.close()


def transfer(from_user: str, to_user: str, amount: int) -> tuple[bool, str]:
    """Validate integer pence and debit, credit and record on one transaction."""
    if type(amount) is not int or not 0 < amount <= MAX_PENCE:
        return False, "Enter a valid positive amount."
    if from_user == to_user:
        return False, "Choose a different recipient."
    conn = _get_conn()
    try:
        conn.execute("BEGIN IMMEDIATE")
        sender = conn.execute("SELECT balance_pence FROM accounts WHERE username = ?", (from_user,)).fetchone()
        recipient = conn.execute("SELECT balance_pence FROM accounts WHERE username = ?", (to_user,)).fetchone()
        if sender is None or recipient is None:
            conn.rollback()
            return False, "Account unavailable."
        if sender[0] < amount:
            conn.rollback()
            return False, "Insufficient balance."
        if recipient[0] > MAX_PENCE - amount:
            conn.rollback()
            return False, "Transfer exceeds supported balance range."
        conn.execute("UPDATE accounts SET balance_pence = balance_pence - ? WHERE username = ?", (amount, from_user))
        conn.execute("UPDATE accounts SET balance_pence = balance_pence + ? WHERE username = ?", (amount, to_user))
        conn.execute("INSERT INTO transfers (from_user,to_user,amount_pence) VALUES (?,?,?)", (from_user, to_user, amount))
        conn.commit()
        current_app.logger.info("event=transfer_completed")
        return True, f"Transferred £{format_pounds(amount)} to {to_user}."
    except sqlite3.Error:
        conn.rollback()
        current_app.logger.warning("event=transfer_failed storage_error")
        return False, "Transfer unavailable; no funds moved."
    finally:
        conn.close()


# Compatibility names for the original teaching store; monetary units are now pence.
store_verify = verify_user
store_balance = get_balance
store_transfer = transfer
