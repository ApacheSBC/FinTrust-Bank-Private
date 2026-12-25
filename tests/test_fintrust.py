"""Security regression checks against disposable SQLite databases; no network."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import secrets
import sqlite3
import tempfile
import threading
import unittest

from app.app import create_app
from app.models.store import MAX_PENCE, format_pounds, get_balance, get_history, parse_amount, seed_demo, transfer


class FinTrustTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "demo.sqlite"
        self.app = create_app({"TESTING": True, "DATABASE": str(self.db), "SECRET_KEY": secrets.token_hex(32)})
        self.passwords = {user: secrets.token_urlsafe(24) for user in ("student", "alice", "bob")}
        with self.app.app_context():
            self.assertTrue(seed_demo(self.passwords))
        self.client = self.app.test_client()

    def token(self, client, endpoint="/login"):
        response = client.get(endpoint)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def login(self, client=None, username="student"):
        client = client or self.client
        return client.post("/login", data={"username": username, "password": self.passwords[username],
                                          "csrf_token": self.token(client)})

    def form_transfer(self, to, amount, **extra):
        data = {"to_user": to, "amount": amount, "csrf_token": self.token(self.client, "/dashboard"), **extra}
        return self.client.post("/dashboard", data=data, follow_redirects=True)

    def balances(self):
        with self.app.app_context():
            return tuple(get_balance(user) for user in ("student", "alice", "bob"))

    def test_health_and_security_headers(self):
        response = self.client.get("/health")
        self.assertEqual(response.json, {"status": "ok"})
        self.assertEqual(response.headers["Cache-Control"], "no-store")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertIn("frame-ancestors 'none'", response.headers["Content-Security-Policy"])
        self.assertNotIn(b"fonts.googleapis", self.client.get("/").data)

    def test_dashboard_requires_login(self):
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertEqual(self.client.post("/dashboard", data={"to_user": "alice", "amount": "1"}).status_code, 400)
        self.assertEqual(self.balances(), (100000, 50000, 25000))

    def test_login_and_cookie_flags(self):
        res = self.login()
        self.assertEqual(res.status_code, 303)
        cookie = res.headers["Set-Cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)
        self.assertIn(b"1,000.00", self.client.get("/dashboard").data)

    def test_login_wrong_password(self):
        self.assertEqual(self.client.post("/login", data={"username": "student", "password": secrets.token_urlsafe(24),
            "csrf_token": self.token(self.client)}).status_code, 401)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_login_csrf_missing_and_tampered(self):
        data = {"username": "student", "password": self.passwords["student"]}
        self.assertEqual(self.client.post("/login", data=data).status_code, 400)
        self.token(self.client)
        data["csrf_token"] = secrets.token_urlsafe(32)
        self.assertEqual(self.client.post("/login", data=data).status_code, 400)

    def test_login_rotates_csrf(self):
        old_token = self.token(self.client)
        self.assertEqual(self.client.post("/login", data={"username": "student", "password": self.passwords["student"],
            "csrf_token": old_token}).status_code, 303)
        self.assertNotEqual(old_token, self.token(self.client, "/dashboard"))

    def test_logout_requires_post_and_csrf(self):
        self.login()
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        self.assertEqual(self.client.post("/logout", data={"csrf_token": self.token(self.client, "/dashboard")}).status_code, 303)
        self.assertEqual(self.client.get("/dashboard").status_code, 302)

    def test_transfer_csrf_rejected(self):
        self.login()
        self.assertEqual(self.client.post("/dashboard", data={"to_user":"alice","amount":"2.00"}).status_code, 400)
        self.assertEqual(self.balances(), (100000, 50000, 25000))

    def test_transfer_exact_pence_and_authenticated_sender(self):
        self.login()
        response = self.form_transfer("alice", "0.01", from_user="bob")
        self.assertIn(b"Transferred", response.data)
        self.assertEqual(self.balances(), (99999, 50001, 25000))
        with self.app.app_context():
            self.assertEqual(get_history("student"), [("student", "alice", 1)])
            self.assertEqual(get_history("bob"), [])

    def test_history_isolation(self):
        self.login()
        self.form_transfer("alice", "12.34")
        bob = self.app.test_client()
        self.login(bob, "bob")
        self.assertIn(b"No transfers yet", bob.get("/dashboard").data)
        alice = self.app.test_client()
        self.login(alice, "alice")
        self.assertIn(b"Received from student", alice.get("/dashboard").data)

    def test_amount_validation_and_formatting(self):
        self.assertEqual(parse_amount("1.2"), 120)
        self.assertEqual(parse_amount("0.01"), 1)
        self.assertEqual(format_pounds(100001), "1,000.01")
        for value in ("0", "-1", "0.001", "NaN", "inf", "1e2", "1.234", " 1", "1.", "", "99999999999999999999"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_amount(value)

    def test_bad_transfer_values_rejected(self):
        with self.app.app_context():
            for value in (0,-1,1.5,float("nan"),float("inf"),True,MAX_PENCE+1):
                self.assertFalse(transfer("student","alice",value)[0])
            self.assertFalse(transfer("student","student",10)[0])
            self.assertFalse(transfer("student","does-not-exist",10)[0])
            self.assertFalse(transfer("student","alice",100001)[0])
            self.assertEqual(get_history("student"), [])
        self.assertEqual(self.balances(), (100000, 50000, 25000))

    def test_invalid_form_amount_leaves_balance_unchanged(self):
        self.login()
        res = self.form_transfer("alice", "0.001")
        self.assertIn(b"up to two decimal places", res.data)
        self.assertEqual(self.balances(), (100000, 50000, 25000))

    def test_atomic_rollback_on_ledger_failure(self):
        # Failure injected only into this temporary database.
        with sqlite3.connect(self.db) as conn:
            conn.execute("CREATE TRIGGER reject_test_insert BEFORE INSERT ON transfers BEGIN SELECT RAISE(ABORT, 'fixture'); END")
        with self.app.app_context():
            result = transfer("student","alice",1)
            self.assertFalse(result[0])
            self.assertNotIn("fixture", result[1])
            self.assertEqual(get_history("student"), [])
        self.assertEqual(self.balances(), (100000, 50000, 25000))

    def test_concurrent_spending_cannot_overdraw(self):
        barrier = threading.Barrier(2)
        def attempt(recipient):
            with self.app.app_context():
                barrier.wait(timeout=5)
                return transfer("student", recipient, 80000)[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(attempt, ("alice", "bob")))
        self.assertEqual(sorted(outcomes), [False, True])
        balances = self.balances()
        self.assertEqual(balances[0], 20000)
        self.assertEqual(sum(balances), 175000)

    def test_seed_does_not_replace_accounts(self):
        with self.app.app_context():
            self.assertTrue(transfer("student","alice",1)[0])
            self.assertFalse(seed_demo({u:secrets.token_urlsafe(24) for u in self.passwords}))
        self.assertEqual(self.balances(), (99999, 50001, 25000))
        self.assertEqual(self.login().status_code, 303)

    def test_password_is_hashed(self):
        with sqlite3.connect(self.db) as conn:
            stored = conn.execute("SELECT password_hash FROM users WHERE username = ?", ("student",)).fetchone()[0]
        self.assertNotEqual(stored, self.passwords["student"])
        self.assertTrue(stored.startswith("scrypt:"))

    def test_legacy_db_is_not_changed(self):
        legacy = self.db.with_name("legacy.sqlite")
        with sqlite3.connect(legacy) as conn:
            conn.execute("CREATE TABLE accounts (username TEXT PRIMARY KEY, balance REAL)")
            conn.execute("INSERT INTO accounts VALUES ('fixture', 12.34)")
        before = legacy.read_bytes()
        with self.assertRaisesRegex(RuntimeError, "Legacy demo database"):
            create_app({"DATABASE": str(legacy)})
        self.assertEqual(before, legacy.read_bytes())

    def test_fresh_demo_requires_explicit_seed(self):
        empty_app = create_app({"TESTING": True, "DATABASE": str(self.db.with_name("empty.sqlite"))})
        with empty_app.app_context():
            self.assertIsNone(get_balance("student"))

    def test_sql_injection_like_username_is_not_an_account(self):
        response = self.client.post("/login", data={"username": "' OR 1=1 --", "password": self.passwords["student"],
                                                   "csrf_token": self.token(self.client)})
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
