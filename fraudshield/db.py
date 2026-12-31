import os, sqlite3, hashlib, hmac, secrets
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def password_hash(password):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 600000
    )
    return salt + ":" + digest.hex()


def verify_password(password, encoded):
    salt, digest = encoded.split(":")
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 600000
    )
    return hmac.compare_digest(actual.hex(), digest)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Database:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self, demo=True):
        with self.connect() as c:
            c.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL, name TEXT NOT NULL, role TEXT NOT NULL
                CHECK(role IN ('admin','analyst','customer')),
                balance INTEGER DEFAULT 0, usual_spend REAL DEFAULT 4000,
                created_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(
                token TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id),
                expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS transactions(
                id TEXT PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES users(id),
                merchant TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>0),
                location TEXT NOT NULL, new_device INTEGER, new_location INTEGER,
                attempts INTEGER, night INTEGER, international INTEGER,
                score REAL, explanation TEXT, status TEXT NOT NULL,
                created_at TEXT NOT NULL, simulated INTEGER NOT NULL DEFAULT 0,
                scenario TEXT, resolution TEXT, reviewed_by INTEGER REFERENCES users(id));
            CREATE INDEX IF NOT EXISTS tx_customer ON transactions(customer_id, created_at);
            CREATE TABLE IF NOT EXISTS audit(
                id INTEGER PRIMARY KEY, actor_id INTEGER REFERENCES users(id),
                action TEXT NOT NULL, target TEXT, detail TEXT, created_at TEXT NOT NULL);
            """)
            if demo and not c.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                for username, pw, name, role, balance in [
                    (
                        "admin",
                        os.getenv("ADMIN_PASSWORD", "AdminDemo@123"),
                        "Security Administrator",
                        "admin",
                        0,
                    ),
                    (
                        "analyst",
                        os.getenv("ANALYST_PASSWORD", "AnalystDemo@123"),
                        "Fraud Analyst",
                        "analyst",
                        0,
                    ),
                    (
                        "customer",
                        os.getenv("CUSTOMER_PASSWORD", "CustomerDemo@123"),
                        "Demo Customer",
                        "customer",
                        25000000,
                    ),
                    (
                        "priya",
                        os.getenv("PRIYA_PASSWORD", "CustomerDemo@123"),
                        "Priya Sharma",
                        "customer",
                        18000000,
                    ),
                    (
                        "arjun",
                        os.getenv("ARJUN_PASSWORD", "CustomerDemo@123"),
                        "Arjun Rao",
                        "customer",
                        32000000,
                    ),
                ]:
                    c.execute(
                        "INSERT INTO users(username,password,name,role,balance,created_at) VALUES (?,?,?,?,?,?)",
                        (username, password_hash(pw), name, role, balance, utcnow()),
                    )
            elif (
                not demo
                and not c.execute("SELECT 1 FROM users WHERE role='admin'").fetchone()
            ):
                pw = os.getenv("ADMIN_PASSWORD", "")
                if len(pw) < 12:
                    raise RuntimeError(
                        "Set ADMIN_PASSWORD (12+ characters) before starting non-demo mode."
                    )
                c.execute(
                    "INSERT INTO users(username,password,name,role,created_at) VALUES (?,?,?,?,?)",
                    ("admin", password_hash(pw), "Administrator", "admin", utcnow()),
                )


def audit(c, actor, action, target=None, detail=None):
    c.execute(
        "INSERT INTO audit(actor_id,action,target,detail,created_at) VALUES (?,?,?,?,?)",
        (actor, action, target, detail, utcnow()),
    )
