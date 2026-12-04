# PayGate: project context

Read this first. It is the one context file for the people and coding agents working on PayGate.

- Written 4 December 2026 at the super{set} hackathon, Track 2 (Reliability in Privacy Agents).
- Status: working prototype, built 4 December 2026. See "Run it" and "What is built".
- Every fact carries its status in brackets: **[verified]** means checked today, anything else says where it came from.

## Run it

```
uv sync
uv run uvicorn server:app --port 8010     # then open http://localhost:8010
uv run python check.py                    # tests the claims, exits non-zero if one fails
```

It runs without a model key: the model's answers for the scripted payments are saved in `data/model_cache.json`,
and anything not saved falls back to a code matcher. With `GEMINI_API_KEY` in the environment the model is called live.

## One line

Before a large payment is approved, check that the recipient company is real, healthy and the one you think it is, and do it with an agent that never sees the payment amount.

## The problem

A treasury analyst at a mid-size company gets an approval request: wire $2.3M to "Acme Supply Partners LLC". Today they do one of two things:

1. Search the company name and trust what comes up.
2. Approve it because someone senior already approved the invoice.

Neither is a check. The real check (is it registered, active, a lookalike, a shell, have the bank details changed?) takes 30 minutes or more across several websites, so it is skipped on routine payments. [30 minutes is our estimate, no source]

That gap is what business email compromise (BEC) uses: an attacker swaps in a fake vendor or new bank details.

- FBI IC3 report for 2025: 24,768 BEC complaints, $3.046 billion in reported losses (2024: 21,442 complaints, $2.77 billion). BEC is second by loss, mostly wire transfers. [press coverage of the report, April 2026; report itself not opened]
- That is about $123,000 per complaint. This is an **average** (our division). The first idea brief said "median $125K" and "$2.7B a year": those are the 2022 average and total. Do not say "median".

**Who feels it:** the treasury or accounts-payable analyst who approves, and the controller or CFO who owns the loss. **Buyer:** treasurer, CFO, head of accounts payable. [our assumption]

## Why this is a privacy-agent problem

An AI agent that does this check is normally handed the whole payment request: amount, payer, bank details, invoice. It then puts pieces of it into prompts, web searches and registry calls. A payment says who you buy from, how much and when, and the bank details are what a fraudster wants. [our reasoning; no evidence gathered yet that treasury teams hold back from AI for this reason]

PayGate's claim: the check needs the recipient's name, country and registration number. It does not need the amount. So the agent never gets it.

## How the check works today

```
invoice approved upstream ─► payment request (payee, bank details, amount)
  ─► analyst searches the name, or trusts the earlier approval ─► approve
```

Nothing compares the payee with a registry or with the vendor's earlier bank details.

## Design options

| Option | What it is | What it costs |
|---|---|---|
| 1. Do nothing | The agent receives the full payment request | Amount, bank details and payer end up in prompts, searches and logs |
| 2. Smallest fix | Mask the amount in the prompt | The amount is also in the invoice text, file names and emails; masking runs after the agent has the document; one miss leaks |
| 3. Fix the cause (**chosen**) | Code splits the request first. The agent is only ever handed the public part. Code joins the evidence with the amount afterwards | More plumbing; the failure modes listed below |

```
payment request
  ─► splitter (code) ─► private part, stays local: amount, bank details, payer, invoice text
                     ─► public part: payee legal name, country, registration number
  ─► verifier agent (model + registry lookups): sees the public part only ─► evidence, each item linked to its source record
  ─► gate (code): evidence + private part + vendor master ─► Approve | Escalate | Block, with reasons
  ─► receipt: what the agent saw, every outbound call, the verdict
```

Two rules follow from this and are not negotiable:

- **The model gathers, code decides.** The payee name is written by a possible attacker, so it may carry instructions. The gate takes structured evidence only; model text is shown as explanation and can never approve a payment.
- **Private fields never leave.** Amount, bank details, payer and invoice text never appear in a prompt, a search query, a registry call or a log line.

Failure modes this design adds:

- A registry lookup tells that registry which company you are interested in. Accepted: name only.
- If the depth of the check depended on the amount, the depth would leak the amount. So every payment gets the same checks, and the amount is used only inside the gate.
- "Not found" is not "fake". Most small private companies are in no global registry. Not found means Escalate, never Block.
- False alarms delay real payments. Count them and show the number.

## The three checks

| Check | Question | Signals in the one-hour build |
|---|---|---|
| Real | Does it exist in an official registry? | Registry record found, status active |
| Healthy | Is it a going concern? | Not dissolved or in liquidation, age of the company, registration not lapsed |
| Who you think it is | Is it the vendor you have paid before? | Exact legal name against the vendor master, lookalike names, bank details changed, parent company changed |

"Healthy" here means registry status and age, not financial statements. Say so in the pitch.

Gate rules as built (worst check wins):

- **Block:** registry status is not active; or the name is a near-match of a known vendor with a different registration and new bank details.
- **Escalate:** not found in a registry; registered less than 12 months ago; bank details differ from the vendor master; parent changed; first payment to this payee above a set amount.
- **Approve:** known vendor, active, exact name, same bank details.

## The demo (90 seconds)

Click down the queue on the left.

1. **Acme Supply Partners LLC, $2.3M:** green Approve. On the right, the amount, bank details, payer and invoice are locked: never handed over.
2. **Siemens AG:** green Approve, looked up live at GLEIF (a real company, a real registry call).
3. **Acrne Supply Partners LLC:** red Block. The two names side by side, "rn" against "m", registered 21 days ago.
4. **Nordhaven Logistics GmbH:** amber Escalate. Bank details differ from the vendor file: call the number on file.
5. **Halcyon Packaging Ltd:** amber Escalate. The owner in the registry is not the owner in the vendor file.
6. Flip the switch to **Ordinary agent** on any payment: same verdict, but the right side turns red and the outbound log highlights the amount, bank details, payer and invoice inside the model's prompt.
7. End on the tiles at the bottom: private fields sent out (0 against 42), bad payments stopped, good payments straight through, injected names approved.

Also in the queue: a dissolved company (Block), a payee with no registry record (Escalate, "not proof it is fake"), a small first payment to a new payee (Approve).

Three things on screen: the verdict card (Real / Healthy / Who you think it is), "what the agent was handed", and every outbound call.

## What is built

| File | What it does |
|---|---|
| `engine.py` | Splitter, outbound log and scanner, name matching, registries (GLEIF live, local stand-in), the model call, the gate |
| `server.py` | Three endpoints and the page |
| `web/index.html` | The one page |
| `check.py` | Runs every payment both ways and tests the claims |
| `data/payments.json` | 8 scripted payments, each with the verdict we expect and whether it is good or bad |
| `data/vendors.json` | The payer's vendor file: 20 vendors with bank details and owner |
| `data/registry.json` | Invented registry records for the invented companies, and a saved copy of the one real record |
| `data/model_cache.json` | The model's saved answers, so the demo replays without a key |

How one payment runs (`PayGate.check` in `engine.py`):

1. `split` takes the request apart: public part (name, country, registration number) and private part.
2. The registry is asked with the public part. A 20-character LEI goes to GLEIF live; anything else goes to the local stand-in.
3. The model is handed the public part and the registry's candidates, and picks the matching record with one sentence of reason. Code accepts the pick only if the number matches, or the name matches once legal forms are dropped.
4. `gate` (code) joins the record with the private part and the vendor file, and returns the verdict. Worst check wins: any red is Block, any amber is Escalate.
5. Every outbound call is recorded and scanned for the payment's own private values.

"Ordinary agent" mode changes one thing: in step 3 the model is handed the whole payment request. The verdict is the same; the exposure is not.

Results of `check.py` on 4 December (our own payments and attack names, not an independent test):

- Verdicts as expected: 8 of 8.
- Bad payments stopped: 4 of 4. Good payments straight through: 3 of 4 (the ownership change is held for a person).
- Private fields in outbound calls: PayGate 0 in 17 calls; ordinary agent 42.
- Bad payments whose payee name carries instructions for the model: 0 of 12 came out as Approve.

**Not built:** proving who owns a bank account, credit scores or financial statements, invoice PDF parsing, ERP integration, sign-in, sanctions lists, a real national registry (Companies House, EDGAR).

Limits to say out loud: the stand-in registry is a local file, so only the GLEIF calls really leave the machine. The scanner looks for the payment's exact values, so the stronger guarantee is structural: the agent code is only ever passed the public part. When a saved answer is replayed, the prompt is shown but not re-sent.

## Data sources

- **GLEIF LEI API:** free, no key. **[verified 4 Dec]** `GET https://api.gleif.org/api/v1/lei-records?filter[entity.legalName]=<name>` returned a real company with status, jurisdiction, creation date, registration status and links to direct and ultimate parent. Limit: only companies that hold an LEI. [limit from memory]
- **UK Companies House API:** free, needs a key; status, incorporation date, overdue accounts, insolvency. [from memory, not tested]
- **SEC EDGAR:** free, no key, needs a User-Agent header; US listed companies only. [from memory, not tested]
- **OFAC sanctions list:** free download. Stretch. [from memory]
- Invented demo companies are in no registry. The demo needs a local fixture registry in the same record shape, plus at least one real company looked up live to show the lookup is real.

## Where it is weak

Our own comparison scored PayGate 5 on the problem, 2 on novelty, 3 on demo, 3 on one-hour build.

- **"This exists."** Vendor and bank-account validation is sold by Trustpair, nsKnox, Eftsure and Creednz, and banks run payee-name checks (UK Confirmation of Payee, EU Verification of Payee). [from memory, not opened today] Our answer: those confirm who owns an account. PayGate lets an agent do the entity check without being handed the payment. Whether any of them makes that claim: not checked.
- **The privacy part can look bolted on.** It is only convincing if the "Ordinary agent" switch visibly leaks.
- **Synthetic data can look like a mock-up.** Keep one live registry call in the demo.
- **Does it need a model at all?** The checks are code. The model resolves a messy name to the right registry record and writes the reasons. Have that answer ready.

## Hackathon constraints

- Judging: Technical Depth, Enterprise Readiness, Product Thinking. The panel is enterprise product people, an investor and ML engineers. [event page, via team notes]
- Submissions due 4:50 pm, demos 5:00 to 6:00 pm. [event page, via team notes]
- No required tools or sponsor APIs. Public data and public APIs are encouraged.

The team's rules for the idea, which every change must keep meeting:

1. A real problem in enterprise, present in finance corporations.
2. A novel technical solution.
3. Demoable, with visuals the judges understand instantly.
4. Connected to our own experience, so we can pitch it with confidence.
5. Buildable in one hour.

## Our link to the problem

- One of us spent four years in change delivery inside a large UK bank. [role verified; their payment-approval story is theirs to tell]
- One of us implemented ERP finance systems, where the supplier master file and payment runs live. [role verified; the link to this problem is our inference]
- One of us built a personal-finance app that reads bank notification emails. [verified]

Open: who has personally seen a payment approved on trust, or a request to change a supplier's bank details? That story opens the pitch.

## Decisions

| Decision | State |
|---|---|
| Does check depth depend on the amount? | Built: no. Same checks for every payment; the amount is used only in the gate (first-payment limit of 50,000) |
| Which registry is live in the demo? | Built: GLEIF, no key. Others are a local stand-in |
| What is the model's job? | Built: pick the matching registry record and say why. Code checks the pick and decides |
| Which model? | Built with `gemini-3.8-flash` (the key we had). Change with `PAYGATE_MODEL`; the call is in `Model.pick` |
| Who has the opening story? | Open |

## Working rules for agents in this repo

- All data is synthetic except public registry records. No real invoices, no real bank details.
- Test the privacy claim, do not assert it: search the outbound log for each payment's amount and bank details; the count must be 0.
- Not found means Escalate.
- Keep the status brackets when a fact from this file is reused in a pitch or a slide.
- No secrets in git. Keys come from the environment.
- Keep it one-hour sized: one server file, one page, fixtures.
- After any change, run `uv run python check.py`. It must pass before a commit.
