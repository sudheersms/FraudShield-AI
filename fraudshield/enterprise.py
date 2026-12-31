"""Demo money transfers, case analysis and reports."""

from fastapi import Depends, HTTPException, Response
from pydantic import BaseModel, Field
from typing import Literal
from .db import audit, password_hash, verify_password
from .model import feature_row
from reportlab.pdfgen import canvas
from email.message import EmailMessage
import time, os, secrets, json, io, smtplib, ssl


class Transfer(BaseModel):
    recipient: str = Field(min_length=1, max_length=60)
    amount: float = Field(ge=1, le=500000, allow_inf_nan=False)
    location: str = Field(min_length=1, max_length=60)
    new_device: bool = False
    new_location: bool = False
    international: bool = False
    night: bool = False
    attempts: int = Field(default=1, ge=1, le=20)


class Confirmation(BaseModel):
    ref: str
    code: str = Field(pattern=r"^[0-9]{6}$")


def setup(db):
    with db.connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS challenge(
          ref TEXT PRIMARY KEY, owner INTEGER UNIQUE, payload TEXT, code TEXT,
          expires INTEGER, remaining INTEGER);
        CREATE TABLE IF NOT EXISTS recipients(
          tx TEXT PRIMARY KEY REFERENCES transactions(id), receiver INTEGER REFERENCES users(id));
        """)


def deliver(username, code, transfer):
    if not os.getenv("SMTP_HOST"):
        return {"preview": code}
    destination = json.loads(os.getenv("DEMO_MAILBOXES", "{}")).get(username)
    if not destination:
        raise HTTPException(400, "This demo user has no configured mailbox")
    msg = EmailMessage()
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = destination
    msg["Subject"] = "FraudShield simulated transfer verification"
    msg.set_content(
        f"Code {code} for INR {transfer.amount:.2f} to {transfer.recipient}. Expires in 5 minutes. Demo only."
    )
    try:
        with smtplib.SMTP_SSL(
            os.environ["SMTP_HOST"],
            int(os.getenv("SMTP_PORT", "465")),
            context=ssl.create_default_context(),
            timeout=8,
        ) as mail:
            mail.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            mail.send_message(msg)
    except (OSError, smtplib.SMTPException, KeyError):
        raise HTTPException(502, "Email delivery failed. Check SMTP configuration.")
    return {"sent": True}


def mount(app, db, user, staff, process, Tx, demo):
    @app.post("/transfers/request")
    def request_transfer(t: Transfer, u=Depends(user)):
        if not demo or u["role"] != "customer":
            raise HTTPException(403, "Demo customer access required")
        ref = secrets.token_urlsafe(20)
        code = f"{secrets.randbelow(1000000):06d}"
        with db.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            target = c.execute(
                "SELECT id FROM users WHERE role='customer' AND username=?",
                (t.recipient,),
            ).fetchone()
            if not target or target["id"] == u["id"]:
                raise HTTPException(400, "Choose another demo customer")
            last = c.execute(
                "SELECT expires FROM challenge WHERE owner=?", (u["id"],)
            ).fetchone()
            if last and os.getenv("SMTP_HOST") and last[0] > time.time() + 240:
                raise HTTPException(
                    429, "Please wait one minute before requesting another email"
                )
            c.execute(
                "INSERT OR REPLACE INTO challenge VALUES (?,?,?,?,?,5)",
                (
                    ref,
                    u["id"],
                    t.model_dump_json(),
                    password_hash(code),
                    int(time.time()) + 300,
                ),
            )
        return {"ref": ref, **deliver(u["username"], code, t)}

    @app.post("/transfers/confirm")
    def confirm(data: Confirmation, u=Depends(user)):
        if not demo or u["role"] != "customer":
            raise HTTPException(403, "Demo customer access required")
        with db.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute(
                "SELECT * FROM challenge WHERE owner=? AND ref=? AND remaining>0 AND expires>?",
                (u["id"], data.ref, time.time()),
            ).fetchone()
            if not row:
                raise HTTPException(
                    409, "Code expired or already used. Request a new code."
                )
            if not verify_password(data.code, row["code"]):
                c.execute(
                    "UPDATE challenge SET remaining=remaining-1 WHERE ref=?",
                    (data.ref,),
                )
                c.commit()
                raise HTTPException(400, "Incorrect code")
            c.execute("DELETE FROM challenge WHERE ref=?", (data.ref,))
            details = json.loads(row["payload"])
            name = details.pop("recipient")
            target = c.execute(
                "SELECT id FROM users WHERE username=?", (name,)
            ).fetchone()[0]
            tx = process(
                c,
                u,
                Tx(merchant="Transfer to " + name, **details),
                u["id"],
                True,
                "transfer",
            )
            c.execute("INSERT INTO recipients VALUES (?,?)", (tx["id"], target))
            if tx["status"] == "approved":
                c.execute(
                    "UPDATE users SET balance=balance+? WHERE id=?",
                    (round(tx["amount"] * 100), target),
                )
            audit(c, u["id"], "transfer.verified", tx["id"])
            return tx

    @app.get("/incoming")
    def incoming(u=Depends(user)):
        with db.connect() as c:
            return [
                dict(r)
                for r in c.execute(
                    """SELECT t.id,u.username AS sender,t.amount/100.0 AS amount,t.created_at
              FROM recipients r JOIN transactions t ON t.id=r.tx JOIN users u ON u.id=t.customer_id
              WHERE r.receiver=? AND t.status='approved' ORDER BY t.created_at DESC LIMIT 100""",
                    (u["id"],),
                )
            ]

    @app.get("/cases/{tid}")
    def investigation(
        tid: str,
        question: Literal["why", "compare", "history"] = "why",
        u=Depends(staff),
    ):
        with db.connect() as c:
            row = c.execute(
                """SELECT t.*,u.usual_spend FROM transactions t JOIN users u ON t.customer_id=u.id
                             WHERE t.id=?""",
                (tid,),
            ).fetchone()
            if not row:
                raise HTTPException(404, "Unknown case")
            history = c.execute(
                """SELECT COUNT(*),AVG(amount),SUM(score>=40) FROM transactions
                WHERE customer_id=? AND created_at<?""",
                (row["customer_id"], row["created_at"]),
            ).fetchone()
        X = feature_row(
            row["amount"] / 100,
            row["usual_spend"],
            *[
                row[k]
                for k in (
                    "new_device",
                    "new_location",
                    "attempts",
                    "night",
                    "international",
                )
            ],
        )
        if question == "compare":
            scores = [
                f"{name}: {m.predict_proba(X)[0,1]*100:.1f}/100"
                for name, m in app.state.model.models.items()
            ]
            return {
                "answer": " · ".join(scores)
                + ". Only logistic regression determines the initial decision."
            }
        if question == "history":
            return {
                "answer": f"This account has {history[0]} earlier outgoing payments. Their mean was INR {(history[1] or 0)/100:,.2f}. {history[2] or 0} were flagged. This payment is INR {row['amount']/100:,.2f}."
            }
        top = json.loads(row["explanation"])[:3]
        reasons = ", ".join(f"{e['feature'].lower()} ({e['impact']:+.2f})" for e in top)
        return {
            "answer": f"The model scored this payment {row['score']}/100. The strongest contributions to log-odds were {reasons}. Positive values increase the score. Check the account history before resolving the case."
        }

    @app.get("/report.pdf")
    def report(u=Depends(staff)):
        with db.connect() as c:
            rows = c.execute(
                "SELECT * FROM transactions ORDER BY created_at DESC,rowid DESC"
            ).fetchall()
        buf = io.BytesIO()
        pdf = canvas.Canvas(buf, pagesize=(595, 842))
        pdf.setTitle("FraudShield | Simulation report")
        for i in range(0, max(len(rows), 1), 32):
            pdf.setFillColorRGB(0.04, 0.12, 0.19)
            pdf.rect(0, 731, 595, 111, fill=1, stroke=0)
            pdf.setFillColorRGB(1, 1, 1)
            pdf.setFont("Helvetica-Bold", 20)
            pdf.drawString(34, 799, "FraudShield AI   /   Simulation report")
            pdf.setFont("Helvetica", 11)
            pdf.drawString(
                34,
                772,
                f"{len(rows)} payments    |    {sum(r['score']>=40 for r in rows)} flagged    |    {sum(r['status'] in ('held','review') for r in rows)} pending",
            )
            pdf.drawString(
                34,
                750,
                "Synthetic ledger     /     INR     /     UTC     /     Flagged at 40 or above",
            )
            pdf.setFillColorRGB(0.08, 0.17, 0.25)
            pdf.setFont("Helvetica-Bold", 9)
            for x, h in zip(
                [34, 134, 235, 371, 449, 501],
                ["Transaction", "Date & time", "Merchant", "INR", "Risk", "Status"],
            ):
                pdf.drawString(x, 705, h)
            pdf.setFont("Helvetica", 8)
            for j, r in enumerate(rows[i : i + 32]):
                for x, val in zip(
                    [34, 134, 235, 371, 449, 501],
                    [
                        r["id"],
                        r["created_at"][:16].replace("T", " "),
                        r["merchant"][:20],
                        f"{r['amount']/100:,.2f}",
                        r["score"],
                        r["status"],
                    ],
                ):
                    pdf.drawString(
                        x,
                        682 - j * 19,
                        str(val).encode("latin1", "replace").decode("latin1"),
                    )
            pdf.drawString(
                34, 35, f"Page {i//32+1}   |   Model flags are not verified fraud."
            )
            pdf.showPage()
        pdf.save()
        return Response(buf.getvalue(), media_type="application/pdf")
