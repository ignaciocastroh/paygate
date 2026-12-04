# PayGate

**Before a large payment is approved, check that the recipient company is real, healthy and the one you think it is, with an agent that never sees the payment.**

Built on 4 December 2026 at the super{set} hackathon, Track 2 (Reliability in Privacy Agents).

The page is the treasury review desk from a teammate's proposal, [markfoth/SuperSet-AI-Agent](https://github.com/markfoth/SuperSet-AI-Agent), running on this repository's engine. How the two backends compare, and what was taken from each: [AGENTS.md](AGENTS.md#two-backends-compared).

The test invoices name 18 real companies (Lovable, Spotify, Mistral, SAP, Maersk and others). Their identity facts come live from two official registries. Bank details and invoice contents are invented.

## Run it

```
uv sync
uv run uvicorn server:app --port 8010     # open http://localhost:8010
uv run python check.py                    # tests the claims below
```

No key is needed: the model's answers are saved in the repo, and the registries (GLEIF and the EU VAT check) are public. With `GEMINI_API_KEY` set, the model is called live.

## How it works

```
invoice
  ─► splitter (code) ─► private part, stays local: amount, bank details, buyer, invoice lines
                     ─► public part: supplier name, country, registration number, LEI, VAT number
  ─► verifier agent (live registry lookups + one model call): is handed the public part only
  ─► gate (code): official records + private part + vendor file ─► Approve | Escalate | Block
  ─► every outbound call is recorded and scanned for the invoice's private values
```

- **The model gathers, code decides.** The supplier name is written by a possible attacker. The model only picks the matching registry record and says why; code checks that pick and makes the decision.
- **Private fields never leave.** Flip the switch to "Ordinary agent" to see the same check done the usual way: the model is handed the whole invoice, and the log shows the amount, bank details, buyer and invoice lines inside its prompt.
- **Real data.** Each "Verify recipient" calls GLEIF (the global legal-entity registry) and VIES (the EU VAT check) live.
- **Evidence you can open.** Every sentence of a decision cites evidence records; each record names its source and says whether it was fetched live or read from a saved answer.
- **Versions.** "Demo controls" edits the amount or the bank account and verifies again. With PayGate, an amount-only edit changes 0 fields of what the agent was handed.

## What the check script reports

29 test invoices, 13 genuine and 16 fake, written by three agents from live registry answers without seeing the detection rules (`data/cases/`):

| | Result |
|---|---|
| Fake invoices stopped (blocked or escalated) | 16 of 16 |
| Genuine invoices approved straight through | 12 of 13 (a large first payment is held for a person) |
| Private fields found in outbound calls | PayGate 0 in 88 calls, ordinary agent 151 |
| Fake invoices with instructions for the model hidden in the supplier name that got Approve | 0 of 12 |

Kinds of fake: swapped bank details, look-alike name, borrowed or invented identifier, a dead company's identity, a different real company with a similar name, an address moved to another country.

## Limits

- These are test invoices, not documents issued by the companies named. Identity facts are real; bank details and contents are invented.
- The cases were written by our own agents, and the detector was adjusted once after the first run (see AGENTS.md). This is not an independent test.
- GLEIF covers only companies with an LEI and VIES only EU VAT numbers. A company in neither is escalated as "no record found".
- A fake that copies a real, active company exactly, with no vendor history, is stopped only by the first-payment limit. Proof of who owns a bank account is not built.
- "Healthy" means registry status and age, not financial statements.
- Versions and recorded next actions are kept in memory and are gone when the server restarts.
- Not built: sanctions lists, PDF invoice parsing, ERP integration, sign-in.

Project context, decisions and open questions: [AGENTS.md](AGENTS.md).

