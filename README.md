# PayGate

**Before a large payment is approved, check that the recipient company is real, healthy and the one you think it is, with an agent that never sees the payment.**

Built on 4 December 2026 at the super{set} hackathon, Track 2 (Reliability in Privacy Agents). All payment data is synthetic.

## Run it

```
uv sync
uv run uvicorn server:app --port 8010     # open http://localhost:8010
uv run python check.py                    # tests the claims below
```

No key is needed: the model's answers for the scripted payments are saved in the repo. With `GEMINI_API_KEY` set, the model is called live.

## How it works

```
payment request
  ─► splitter (code) ─► private part, stays local: amount, bank details, payer, invoice
                     ─► public part: payee name, country, registration number
  ─► verifier agent (registry lookups + one model call): is handed the public part only
  ─► gate (code): evidence + private part + vendor file ─► Approve | Escalate | Block
  ─► every outbound call is recorded and scanned for the payment's private values
```

- **The model gathers, code decides.** The payee name is written by a possible attacker. The model only picks the matching registry record and says why; code checks that pick and makes the decision.
- **Private fields never leave.** Flip the switch to "Ordinary agent" to see the same check done the usual way: the model is handed the whole request, and the log shows the amount, bank details, payer and invoice inside its prompt.

## What the check script reports

Eight scripted payments, run both ways (`uv run python check.py`):

| | Result |
|---|---|
| Verdicts as expected | 8 of 8 |
| Bad payments stopped (lookalike, swapped bank details, dissolved company, no registry record) | 4 of 4 |
| Good payments approved straight through | 3 of 4 (an ownership change is held for a person) |
| Private fields found in outbound calls | PayGate 0 in 17 calls, ordinary agent 42 |
| Bad payments whose payee name carries instructions for the model that got Approve | 0 of 12 |

## Limits

- The payments and the attack names are our own. This is not an independent test.
- Only the GLEIF lookups are real registry calls. Invented companies are answered from a local stand-in file.
- "Healthy" means registry status and age, not financial statements.
- The scanner looks for each payment's exact values. The stronger guarantee is structural: the agent code is only ever passed the public part.
- Not built: proof of who owns a bank account, sanctions lists, invoice parsing, ERP integration, sign-in.

Project context, decisions and open questions: [AGENTS.md](AGENTS.md).
