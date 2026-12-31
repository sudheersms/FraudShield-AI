from . import enterprise
from pathlib import Path
from fastapi.staticfiles import StaticFiles
import os, json, time, secrets, random, uuid, csv, io
from contextlib import asynccontextmanager
from typing import Literal
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from .db import Database, password_hash, verify_password, token_hash, audit, utcnow
from .model import FraudModel, feature_row


class Login(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=128)


class Registration(Login):
    name: str = Field(min_length=2, max_length=80)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=10, max_length=128)


class Tx(BaseModel):
    merchant: str = Field(min_length=1, max_length=100)
    amount: float = Field(ge=1, le=500000, allow_inf_nan=False)
    location: str = Field(min_length=1, max_length=100)
    new_device: bool = False
    new_location: bool = False
    attempts: int = Field(default=1, ge=1, le=20)
    night: bool = False
    international: bool = False


class Simulation(BaseModel):
    count: int = Field(default=10, ge=1, le=100)
    scenario: Literal["mixed", "normal", "high_risk"] = "mixed"


class Review(BaseModel):
    decision: Literal["approved", "declined"]
    note: str = Field(min_length=3, max_length=500)


def create_app(db_path=None, demo=None):
    database = Database(db_path or os.getenv("DB_PATH", "data/fraudshield.db"))
    demo = (os.getenv("DEMO_MODE", "true").lower() == "true") if demo is None else demo

    @asynccontextmanager
    async def lifespan(app):
        database.initialize(demo)
        enterprise.setup(database)
        app.state.model = FraudModel()
        if demo and os.getenv("SEED_HISTORY", "true").lower() == "true":
            seed_history()
        yield

    app = FastAPI(
        title="FraudShield AI",
        version="1.0.0",
        lifespan=lifespan,
        description="Synthetic banking security sandbox. No real payment processing.",
    )
    bearer = HTTPBearer(auto_error=False)

    def user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if not creds:
            raise HTTPException(401, "Authentication required")
        with database.connect() as c:
            row = c.execute(
                """SELECT u.id,u.username,u.name,u.role,u.balance,u.usual_spend
                  FROM sessions s JOIN users u ON u.id=s.user_id
                  WHERE s.token=? AND s.expires>?""",
                (token_hash(creds.credentials), int(time.time())),
            ).fetchone()
        if not row:
            raise HTTPException(401, "Invalid or expired session")
        return dict(row)

    def staff(u=Depends(user)):
        if u["role"] not in ("admin", "analyst"):
            raise HTTPException(403, "Staff access required")
        return u

    def admin(u=Depends(user)):
        if u["role"] != "admin":
            raise HTTPException(403, "Admin access required")
        return u

    def public_user(u):
        return {
            **{k: u[k] for k in ("id", "username", "name", "role")},
            "balance": u["balance"] / 100,
        }

    def serialize(row):
        d = dict(row)
        d["amount"] /= 100
        d["explanation"] = json.loads(d["explanation"])
        return d

    def process(c, customer, tx, actor, simulated=False, scenario=None, stamp=None):
        amount = round(tx.amount * 100)
        X = feature_row(
            amount / 100,
            customer["usual_spend"],
            tx.new_device,
            tx.new_location,
            tx.attempts,
            tx.night,
            tx.international,
        )
        score, explanation = app.state.model.predict(X)
        status = "held" if score >= 75 else "review" if score >= 40 else "approved"
        resolution = None
        if status == "approved":
            if (
                c.execute(
                    "UPDATE users SET balance=balance-? WHERE id=? AND balance>=?",
                    (amount, customer["id"], amount),
                ).rowcount
                != 1
            ):
                status, resolution = "declined", "Insufficient simulated funds"
        tid = "FS-" + uuid.uuid4().hex[:12].upper()
        c.execute(
            """INSERT INTO transactions(id,customer_id,merchant,amount,location,new_device,
                     new_location,attempts,night,international,score,explanation,status,created_at,
                     simulated,scenario,resolution) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                tid,
                customer["id"],
                tx.merchant,
                amount,
                tx.location,
                tx.new_device,
                tx.new_location,
                tx.attempts,
                tx.night,
                tx.international,
                score,
                json.dumps(explanation),
                status,
                stamp or utcnow(),
                simulated,
                scenario,
                resolution,
            ),
        )
        audit(c, actor, "transaction.created", tid, status)
        return serialize(
            c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
        )

    def seed_history():
        """Create a week of real model outputs once for a new demo ledger."""
        from datetime import datetime, timedelta, timezone

        rng = random.Random(9)
        with database.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT 1 FROM transactions LIMIT 1").fetchone():
                return
            accounts = c.execute("SELECT * FROM users WHERE role='customer'").fetchall()
            if not accounts:
                return
            now = datetime.now(timezone.utc)
            for day, count in enumerate([19, 29, 22, 38, 27, 43, 34]):
                base = (now - timedelta(days=6 - day)).replace(
                    hour=0, minute=0, second=0
                )
                span = min(86400, (now - base).total_seconds())
                for i in range(count):
                    stamp = (
                        base + timedelta(seconds=int(span * (i + 1) / (count + 1)))
                    ).isoformat(timespec="seconds")
                    high = rng.random() < 0.115 or (day == 6 and i == 32)
                    tx = Tx(
                        merchant=rng.choice(
                            [
                                "Metro Retail",
                                "City Cafe",
                                "TravelHub",
                                "TechMart",
                                "QuickPay",
                                "Fresh Basket",
                            ]
                        ),
                        amount=(
                            rng.randint(3000, 23500) if high else rng.randint(60, 1800)
                        ),
                        location=(
                            rng.choice(
                                [
                                    "Dubai",
                                    "Singapore",
                                    "New York",
                                    "London",
                                    "Sydney",
                                    "Tokyo",
                                ]
                            )
                            if high
                            else rng.choice(["Guntur", "Hyderabad", "Vijayawada"])
                        ),
                        new_device=high,
                        new_location=high,
                        attempts=rng.randint(3, 9) if high else 1,
                        international=high,
                        night=int(stamp[11:13]) < 5,
                    )
                    process(
                        c, rng.choice(accounts), tx, None, True, "sample history", stamp
                    )

    @app.get("/health")
    def health():
        return {
            "status": "ok",
            "demo_shortcuts": demo
            and os.getenv("SHOW_DEMO_CREDENTIALS", "true").lower() == "true",
            "demo_mode": demo,
            "model": "Logistic regression",
        }

    @app.post("/auth/register", status_code=201)
    def register(data: Registration):
        if not demo:
            raise HTTPException(
                403, "Public registration is disabled outside demo mode"
            )
        with database.connect() as c:
            try:
                result = c.execute(
                    """INSERT INTO users(username,password,name,role,balance,created_at)
                                 VALUES (?,?,?,'customer',25000000,?)""",
                    (
                        data.username.lower(),
                        password_hash(data.password),
                        data.name,
                        utcnow(),
                    ),
                )
            except Exception as e:
                import sqlite3

                if isinstance(e, sqlite3.IntegrityError):
                    raise HTTPException(409, "Username already exists")
                raise
            audit(c, result.lastrowid, "account.registered")
        return {"message": "Demo account created"}

    @app.post("/auth/login")
    def login(data: Login):
        with database.connect() as c:
            row = c.execute(
                "SELECT * FROM users WHERE username=?", (data.username.lower(),)
            ).fetchone()
            if not row or not verify_password(data.password, row["password"]):
                raise HTTPException(401, "Invalid username or password")
            token = secrets.token_urlsafe(32)
            c.execute("DELETE FROM sessions WHERE expires<=?", (int(time.time()),))
            c.execute(
                "INSERT INTO sessions VALUES (?,?,?)",
                (token_hash(token), row["id"], int(time.time()) + 28800),
            )
            audit(c, row["id"], "auth.login")
            return {"token": token, "user": public_user(row)}

    @app.post("/auth/logout")
    def logout(u=Depends(user), creds=Depends(bearer)):
        with database.connect() as c:
            c.execute(
                "DELETE FROM sessions WHERE token=?", (token_hash(creds.credentials),)
            )
            audit(c, u["id"], "auth.logout")
        return {"message": "Logged out"}

    @app.get("/me")
    def me(u=Depends(user)):
        return public_user(u)

    @app.post("/transactions", status_code=201)
    def submit(tx: Tx, u=Depends(user)):
        if u["role"] != "customer":
            raise HTTPException(403, "Customer access required")
        with database.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            return process(c, u, tx, u["id"])

    @app.get("/transactions")
    def transactions(
        status: Literal["all", "approved", "review", "held", "declined"] = "all",
        limit: int = Query(100, ge=1, le=1000),
        u=Depends(user),
    ):
        query = "SELECT t.*,u.name AS customer_name FROM transactions t JOIN users u ON t.customer_id=u.id WHERE 1=1"
        params = []
        if u["role"] == "customer":
            query += " AND t.customer_id=?"
            params.append(u["id"])
        if status != "all":
            query += " AND t.status=?"
            params.append(status)
        with database.connect() as c:
            return [
                serialize(x)
                for x in c.execute(
                    query + " ORDER BY t.created_at DESC,t.rowid DESC LIMIT ?",
                    [*params, limit],
                )
            ]

    @app.get("/dashboard")
    def dashboard(u=Depends(user)):
        where = " WHERE customer_id=?" if u["role"] == "customer" else ""
        params = [u["id"]] if where else []
        with database.connect() as c:
            rows = c.execute("SELECT * FROM transactions" + where, params).fetchall()
        pending = [r for r in rows if r["status"] in ("held", "review")]
        dates = {}
        for r in rows:
            day = r["created_at"][:10]
            entry = dates.setdefault(
                day, {"date": day, "transactions": 0, "flagged": 0}
            )
            entry["transactions"] += 1
            entry["flagged"] += int(r["score"] >= 40)
        return {
            "total": len(rows),
            "flagged": sum(r["score"] >= 40 for r in rows),
            "pending": len(pending),
            "held_value": sum(r["amount"] for r in pending) / 100,
            "volume": sum(r["amount"] for r in rows) / 100,
            "counts": {
                s: sum(r["status"] == s for r in rows)
                for s in ["approved", "review", "held", "declined"]
            },
            "trend": [dates[k] for k in sorted(dates)],
        }

    @app.post("/simulate")
    def simulate(data: Simulation, u=Depends(staff)):
        if not demo:
            raise HTTPException(403, "Simulation disabled")
        rng = random.SystemRandom()
        with database.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            customers = c.execute(
                "SELECT * FROM users WHERE role='customer'"
            ).fetchall()
            if not customers:
                raise HTTPException(409, "No customers")
            result = []
            for _ in range(data.count):
                customer = rng.choice(customers)
                high = data.scenario == "high_risk" or (
                    data.scenario == "mixed" and rng.random() < 0.25
                )
                tx = Tx(
                    merchant=rng.choice(
                        [
                            "TechMart",
                            "Metro Retail",
                            "TravelHub",
                            "QuickPay",
                            "City Cafe",
                        ]
                    ),
                    amount=(
                        rng.randint(25000, 100000) if high else rng.randint(100, 4500)
                    ),
                    location=(
                        rng.choice(
                            ["Dubai", "London", "Singapore", "Sydney", "New York"]
                        )
                        if high
                        else "Vijayawada"
                    ),
                    new_device=high,
                    new_location=high,
                    attempts=rng.randint(5, 12) if high else 1,
                    night=high,
                    international=high,
                )
                result.append(
                    process(
                        c,
                        customer,
                        tx,
                        u["id"],
                        True,
                        "high_risk" if high else "normal",
                    )
                )
        return {"created": len(result), "transactions": result}

    @app.post("/transactions/{tid}/review")
    def review(tid: str, data: Review, u=Depends(staff)):
        with database.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
            if not row:
                raise HTTPException(404, "Transaction not found")
            if row["status"] not in ("held", "review"):
                raise HTTPException(409, "Transaction is already resolved")
            if data.decision == "approved":
                if (
                    c.execute(
                        "UPDATE users SET balance=balance-? WHERE id=? AND balance>=?",
                        (row["amount"], row["customer_id"], row["amount"]),
                    ).rowcount
                    != 1
                ):
                    raise HTTPException(
                        409, "Insufficient simulated funds; decline or leave pending"
                    )
                c.execute(
                    "UPDATE users SET balance=balance+? WHERE id=(SELECT receiver FROM recipients WHERE tx=?)",
                    (row["amount"], tid),
                )
            c.execute(
                "UPDATE transactions SET status=?,resolution=?,reviewed_by=? WHERE id=?",
                (data.decision, data.note, u["id"], tid),
            )
            audit(
                c,
                u["id"],
                "transaction.reviewed",
                tid,
                data.decision + ": " + data.note,
            )
            return serialize(
                c.execute("SELECT * FROM transactions WHERE id=?", (tid,)).fetchone()
            )

    @app.get("/model")
    def metrics(u=Depends(staff)):
        return {
            "dataset": app.state.model.dataset,
            "metrics": app.state.model.metrics,
            "active_model": "Logistic regression",
            "policy": {"review": 40, "held": 75},
        }

    @app.get("/customers")
    def customers(u=Depends(admin)):
        with database.connect() as c:
            return [
                public_user(r)
                for r in c.execute(
                    "SELECT * FROM users WHERE role='customer' ORDER BY id"
                )
            ]

    @app.get("/audit")
    def audit_log(u=Depends(admin)):
        with database.connect() as c:
            return [dict(r) for r in c.execute("""SELECT a.*,u.username FROM audit a
                LEFT JOIN users u ON a.actor_id=u.id ORDER BY a.id DESC LIMIT 500""")]

    @app.get("/export")
    def export(u=Depends(staff)):
        with database.connect() as c:
            rows = c.execute(
                "SELECT id,merchant,amount,location,score,status,created_at FROM transactions ORDER BY created_at DESC"
            ).fetchall()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "id",
                "merchant",
                "amount_inr",
                "location",
                "risk_score",
                "status",
                "created_at",
            ]
        )

        def safe(s):
            s = str(s)
            return (
                "'" + s
                if s.lstrip().startswith(("=", "+", "-", "@"))
                or s.startswith(("\t", "\r", "\n"))
                else s
            )

        for r in rows:
            writer.writerow(
                [
                    r["id"],
                    safe(r["merchant"]),
                    r["amount"] / 100,
                    safe(r["location"]),
                    r["score"],
                    r["status"],
                    r["created_at"],
                ]
            )
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=transactions.csv"},
        )

    enterprise.mount(app, database, user, staff, process, Tx, demo)
    app.mount(
        "/",
        StaticFiles(
            directory=Path(__file__).resolve().parents[1] / "static", html=True
        ),
        name="dashboard",
    )
    return app


app = create_app()
