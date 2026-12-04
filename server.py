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
BOARD: dict = {}
BOARD_LOCK = threading.Lock()   # the scoreboard is worked out once, and never blocks a single check


class CheckIn(BaseModel):
    payment_id: str
    mode: str = "paygate"


@app.get("/")
def index():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/api/info")
def info():
    return {"model": engine.MODEL, "model_key": bool(PG.model.key), "today": engine.TODAY.isoformat(),
            "first_payment_limit": engine.FIRST_PAYMENT_LIMIT, "cases": len(PG.payments), "problems": PG.problems}


@app.get("/api/payments")
def payments():
    """The queue as the analyst sees it: no ground truth. The analyst sees the amount; the agent does not."""
    return [{"id": p["id"], "slice": p["slice"], "payee_name": p["payee_name"],
             "amount": f"{p['currency']} {p['amount']:,}", "invoice_no": p["invoice_no"]} for p in PG.payments]


@app.post("/api/check")
def check(body: CheckIn):
    if body.mode not in ("paygate", "ordinary"):
        raise HTTPException(400, "mode must be 'paygate' or 'ordinary'")
    try:
        payment = PG.payment(body.payment_id)
    except StopIteration:
        raise HTTPException(404, "no such payment")
    return PG.check(payment, body.mode, fresh=True)   # a click calls the registries live


@app.get("/api/scoreboard")
def scoreboard():
    with BOARD_LOCK:
        if not BOARD:
            BOARD.update(PG.scoreboard())
        return BOARD


threading.Thread(target=scoreboard, daemon=True).start()   # warm it while the page loads
