"""PayGate demo server. Run: uv run uvicorn server:app --port 8010"""
from __future__ import annotations

import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import engine

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="PayGate")
PG = engine.PayGate()
LOCK = threading.Lock()   # one check at a time keeps the saved-answer file consistent


class CheckIn(BaseModel):
    payment_id: str
    mode: str = "paygate"


@app.get("/")
def index():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/api/info")
def info():
    return {"model": engine.MODEL, "model_key": bool(PG.model.key), "today": engine.TODAY.isoformat(),
            "first_payment_limit": engine.FIRST_PAYMENT_LIMIT}


@app.get("/api/payments")
def payments():
    """The queue as the analyst sees it. The analyst sees the amount; the agent does not."""
    return [{"id": p["id"], "payee_name": p["payee_name"], "amount": f"{p['currency']} {p['amount']:,}",
             "invoice_no": p["invoice_no"]} for p in PG.payments]


@app.post("/api/check")
def check(body: CheckIn):
    if body.mode not in ("paygate", "ordinary"):
        raise HTTPException(400, "mode must be 'paygate' or 'ordinary'")
    try:
        payment = PG.payment(body.payment_id)
    except StopIteration:
        raise HTTPException(404, "no such payment")
    with LOCK:
        return PG.check(payment, body.mode)


@app.get("/api/scoreboard")
def scoreboard():
    with LOCK:
        return PG.scoreboard()
