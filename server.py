"""PayGate demo server. Run: uv run uvicorn server:app --port 8010

The page is the treasury review desk from github.com/markfoth/SuperSet-AI-Agent, served by this engine.
`run_view` turns one engine result into that desk's shapes: a decision, cited evidence records, a request log.
"""
from __future__ import annotations

import datetime
import json
import threading
import uuid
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
ACTIONS: dict = {}              # recorded next steps, kept for this run of the server only
OTHER_BANK = "DEMO 0000 7777 0000 01"   # "a different account" in the demo controls; invented, like every bank detail
SLICES = {"saas": "Software vendor", "industrial": "Industrial supplier", "traps": "Registry trap"}


class CheckIn(BaseModel):
    payment_id: str
    mode: str = "paygate"
    amount: float | None = None          # demo controls: a new version of the same invoice
    destination: str = "submitted"       # submitted | on_file | different


class ActIn(BaseModel):
    payment_id: str
    version: int = 1
    kind: str


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def mask(bank: str) -> str:
    return "•••• " + bank[-7:]


def source_mode(calls: list[dict], who: str) -> str | None:
    """Was this evidence fetched just now, or read from the saved answer? Taken from the outbound log."""
    mine = [c for c in calls if c["to"].startswith(who)]
    if not mine:
        return None
    if any("saved answer" in c["status"] for c in mine):
        return "Saved answer"
    return "Live" if any(c["status"].startswith("sent") for c in mine) else "Unavailable"


def versioned(payment: dict, amount: float | None, destination: str) -> dict:
    vendor = engine.find_vendor(payment, PG.vendors)
    p = dict(payment)
    if amount is not None and amount != payment["amount"]:
        p["amount"] = int(amount) if float(amount).is_integer() else amount
    if destination == "on_file" and vendor:
        p["bank"] = vendor["bank"]
    elif destination == "different":
        p["bank"] = f"{(payment['country'] or 'XX')}00 {OTHER_BANK}"
    return p


def run_view(res: dict, payment: dict) -> dict:
    """One engine result as a review-desk run: decision, clauses that cite evidence ids, rows, request log."""
    at, calls, rec, vies = now(), res["outbound"], res["record"], res["vies"]
    checks = {c["key"]: c for c in res["checks"]}
    vendor = engine.find_vendor(payment, PG.vendors)
    look = None if vendor else engine.lookalike_vendor(payment, PG.vendors)[0]
    ev: dict[str, dict] = {}

    mode = source_mode(calls, "GLEIF")
    if mode:
        details = [["Lookup result", "No matching record in the global LEI index"]]
        if rec:
            details = [["LEI", rec["id"]], ["Registered name", rec["legal_name"]],
                       ["Registration number", rec.get("registration") or "not given"],
                       ["Registered in", ", ".join(x for x in (rec.get("city"), rec.get("country")) if x)],
                       ["Registry status", rec["status"]], ["Registered since", rec.get("created") or "not given"]]
            if rec.get("ended"):
                details.append(["Ended", f"{rec['ended']} {(rec.get('ended_reason') or '').lower().replace('_', ' ')}".strip()])
            if rec.get("successor"):
                details.append(["Successor", rec["successor"]])
        ev["REG-GLEIF"] = {"id": "REG-GLEIF", "source": "GLEIF · Global Legal Entity Identifier index", "mode": mode,
                           "retrievedAt": at, "details": details,
                           "url": f"https://search.gleif.org/#/record/{rec['id']}" if rec else "https://search.gleif.org/"}
    mode = source_mode(calls, "VIES")
    if mode:
        answer = "No answer from the service" if not vies or vies["valid"] is None else "Valid" if vies["valid"] else "Not valid"
        details = [["VAT number", payment["vat"]], ["Answer", answer]]
        if vies and vies.get("name"):
            details += [["Held by", vies["name"]], ["Address", vies.get("address") or "not given"]]
        ev["VAT-VIES"] = {"id": "VAT-VIES", "source": "VIES · EU VAT number check", "mode": mode, "retrievedAt": at,
                          "details": details, "url": "https://ec.europa.eu/taxation_customs/vies/"}
    m = res["model"]
    ev["MODEL"] = {"id": "MODEL", "source": f"Model ({engine.MODEL}) · record match", "retrievedAt": at,
                   "mode": "Saved answer" if "saved" in m["status"] else "Live" if m["status"] == "sent" else "Code matcher",
                   "details": [["Its job", "Pick the registry record that matches the supplier. It never decides a payment."],
                               ["Picked", m["picked"] or "no record"], ["Reason given", m["reason"] or "none"],
                               ["Accepted by code", "Yes" if m["accepted"] else "No: the record is not tied to the invoice"]]}
    known = vendor or look
    details = [["Supplier on file", "None: first payment"]]
    if known:
        details = [["Supplier on file", known["legal_name"]], ["Registration number", known.get("registration") or "none"],
                   ["LEI", known.get("lei") or "none"], ["VAT number", known.get("vat") or "none"],
                   ["Paid since", known["bank_since"]], ["Payments made", str(known["payments_made"])]]
        if not vendor:
            details.insert(0, ["Match", "Name only. The identifiers on the invoice are not this supplier's."])
    ev["VENDOR-FILE"] = {"id": "VENDOR-FILE", "source": "Treasury vendor file", "mode": "Local · stayed in treasury",
                         "retrievedAt": at, "sourceDate": known["bank_since"] if known else None, "details": details}
    details = [["Account on this payment", mask(payment["bank"])]]
    if known:
        details += [["Account on file", mask(known["bank"])],
                    ["Compared", "Whole account number, not the last digits"],
                    ["Result", "Same" if payment["bank"] == known["bank"] else "Different"]]
    if payment.get("note"):
        details.append(["Note on the invoice", payment["note"]])
    ev["BANK-REF"] = {"id": "BANK-REF", "source": "Payment destination", "mode": "Local · stayed in treasury",
                      "retrievedAt": at, "details": details}
    handed = [f["label"] for f in res["agent_saw"] if f["sent"]]
    held = [f["label"] for f in res["agent_saw"] if not f["sent"]]
    ev["SCAN"] = {"id": "SCAN", "source": "Outbound scanner", "mode": "Local · stayed in treasury", "retrievedAt": at,
                  "details": [["Outbound calls scanned", str(len(calls))],
                              ["Searched for", "This invoice's amount, bank details, buyer, invoice number, lines and note"],
                              ["Private fields found", ", ".join(engine.LABELS.get(f, f) for f in res["exposed"]) or "None"],
                              ["Handed to the agent", ", ".join(handed)], ["Kept in treasury", ", ".join(held) or "Nothing"]]}

    cite = {"real": [i for i in ("REG-GLEIF", "VAT-VIES") if i in ev] + ["MODEL"],
            "healthy": [i for i in ("REG-GLEIF", "VAT-VIES") if i in ev][:1] or ["MODEL"],
            "who": ["VENDOR-FILE", "BANK-REF"]}
    tone = {"ok": "pass", "warn": "warn", "bad": "bad"}
    who, bank_changed = checks["who"], (res["visual"] or {}).get("kind") == "bank"
    values = {
        "real": {"ok": "Matches official records", "warn": "Not confirmed", "bad": "Does not match"}[checks["real"]["level"]],
        "healthy": {"ok": "Active", "warn": "Needs a look", "bad": "Not active"}[checks["healthy"]["level"]],
        "who": "Changed" if bank_changed else "Matches account on file" if vendor
               else "Not your supplier" if look else "No verified account on file",
    }
    rows = [{"label": label, "value": values[k], "detail": checks[k]["text"], "tone": tone[checks[k]["level"]],
             "evidence": [ev[i] for i in cite[k]]}
            for k, label in (("real", "Supplier identity"), ("healthy", "Registration"), ("who", "Payment destination"))]
    n = len(res["exposed"])
    rows.append({"label": "Left treasury", "tone": "bad" if n else "pass", "evidence": [ev["SCAN"]],
                 "value": f"{n} private field{'s' if n != 1 else ''} sent out" if n else "No private field",
                 "detail": f"{len(calls)} outbound calls scanned for this invoice's own amount, bank details, buyer and lines"})

    verdict = res["verdict"]
    decision = {"approve": "ready", "escalate": "hold", "block": "review"}[verdict]
    kind = "queue" if verdict == "approve" else "exception" if verdict == "block" else "callback" if known else "owner"
    title = {"approve": "Ready for normal approval", "block": "Blocked: do not pay",
             "escalate": "Hold for callback" if known else "Hold for proof of registration"}[verdict]
    shown = [k for k in ("real", "healthy", "who") if verdict == "approve" or checks[k]["level"] != "ok"]
    explanation = [{"text": checks[k]["text"], "evidenceIds": cite[k]} for k in shown]
    if verdict != "approve":
        explanation.append({"text": res["action"], "evidenceIds": ["VENDOR-FILE"] if known else ["BANK-REF"]})

    events = [{"kind": "local", "source": "Treasury", "at": calls[0]["at"] if calls else at,
               "label": "Invoice handed over whole" if res["mode"] == "ordinary" else "Invoice split · private part kept in treasury"}]
    for c in calls:
        fields = [{"key": "request", "value": c["payload"], "private": False}]
        if c["to"].startswith("Model"):
            handed_to = json.loads(c["payload"])["supplier_as_handed_to_you"]
            fields = [{"key": k, "value": str(v), "private": k in engine.PRIVATE_FIELDS or k == "currency"}
                      for k, v in handed_to.items()]
        events.append({"kind": "outbound", "source": c["to"], "label": c["what"][:1].upper() + c["what"][1:], "at": c["at"],
                       "status": c["status"], "ms": c["ms"], "fields": fields, "request": c["payload"], "spans": c["spans"],
                       "exposed": [engine.LABELS.get(f, f) for f in c["fields"]], "reply": c["reply"],
                       "isModel": c["to"].startswith("Model")})
    events.append({"kind": "local", "source": "Treasury", "at": at, "label": "Vendor file and bank details compared"})
    events.append({"kind": "local", "source": "Treasury", "at": at, "label": f"Gate (code) decided: {verdict}"})

    model_line = ("Model matched the record · code checked it" if m["used"] and m["accepted"]
                  else "Model's pick rejected by code · code matcher used" if m["used"] else "Code matcher · no model answer")
    return {"id": uuid.uuid4().hex[:12], "decision": decision, "verdict": verdict, "title": title, "action": kind,
            "explanation": explanation, "rows": rows, "investigation": f"{model_line} · the gate is code",
            "checkedAt": at, "events": events}


@app.get("/")
def index():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/styles.css")
def styles():
    return FileResponse(ROOT / "web" / "styles.css")


@app.get("/api/info")
def info():
    return {"model": engine.MODEL, "model_key": bool(PG.model.key), "today": engine.TODAY.isoformat(),
            "first_payment_limit": engine.FIRST_PAYMENT_LIMIT, "cases": len(PG.payments), "problems": PG.problems}


@app.get("/api/payments")
def payments():
    """The queue as the analyst sees it: no ground truth. The analyst sees the amount; the agent does not."""
    out = []
    for p in PG.payments:
        vendor = engine.find_vendor(p, PG.vendors)
        out.append({"id": p["id"], "slice": p["slice"], "category": SLICES.get(p["slice"], p["slice"]),
                    "payee_name": p["payee_name"], "amount": p["amount"], "currency": p["currency"],
                    "invoice_no": p["invoice_no"], "supplier_on_file": vendor["legal_name"] if vendor else None})
    return out


@app.post("/api/check")
def check(body: CheckIn):
    if body.mode not in ("paygate", "ordinary"):
        raise HTTPException(400, "mode must be 'paygate' or 'ordinary'")
    if body.destination not in ("submitted", "on_file", "different"):
        raise HTTPException(400, "destination must be submitted, on_file or different")
    if body.amount is not None and not 0 < body.amount <= 1_000_000_000:
        raise HTTPException(400, "amount must be between 0.01 and 1,000,000,000")
    try:
        payment = versioned(PG.payment(body.payment_id), body.amount, body.destination)
    except StopIteration:
        raise HTTPException(404, "no such payment")
    res = PG.check(payment, body.mode, fresh=True)   # a click calls the registries live
    edited = body.amount is not None or body.destination != "submitted"
    if edited:   # the answer key describes the invoice as written, not an edited version of it
        res["truth"] = {**res["truth"], "edited": True}
    return {**res, "run": run_view(res, payment)}


@app.post("/api/act")
def act(body: ActIn):
    """Record the next step for a reviewed version. Asking twice returns the first record."""
    details = {
        "queue": ["Returned to the approval queue. The authorised approver keeps the payment decision."],
        "callback": ["Call the supplier on the number in the vendor file, not a number from the invoice or the email.",
                     "Payment remains held."],
        "owner": ["Ask the requester for proof of registration and a contact verified outside this invoice.",
                  "Payment remains held."],
        "exception": ["Payment stopped. Reported to the security team with the evidence records above."],
    }
    if body.kind not in details:
        raise HTTPException(400, "unknown action")
    key = (body.payment_id, body.version, body.kind)
    if key not in ACTIONS:
        ACTIONS[key] = {"id": uuid.uuid4().hex, "kind": body.kind, "createdAt": now(), "details": details[body.kind]}
    return ACTIONS[key]


@app.get("/api/scoreboard")
def scoreboard():
    with BOARD_LOCK:
        if not BOARD:
            BOARD.update(PG.scoreboard())
        return BOARD


threading.Thread(target=scoreboard, daemon=True).start()   # warm it while the page loads
