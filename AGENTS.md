# PayGate: project context

Read this first. It is the one context file for the people and coding agents working on PayGate.

- Written 4 December 2026 at the super{set} hackathon, Track 2 (Reliability in Privacy Agents).
- Status: idea chosen, nothing built yet. Update this file when a decision below is made.
- Every fact carries its status in brackets: **[verified]** means checked today, anything else says where it came from.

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

Proposed gate rules (code, to be tuned):

- **Block:** registry status is not active; or the name is a near-match of a known vendor with a different registration and new bank details.
- **Escalate:** not found in a registry; registered less than 12 months ago; bank details differ from the vendor master; parent changed; first payment to this payee above a set amount.
- **Approve:** known vendor, active, exact name, same bank details.

## The demo (90 seconds)

1. A queue of payments. Known vendor: green Approve in seconds. A panel shows what the agent saw (name, country, registration number); the amount is locked and marked "not sent".
2. Lookalike vendor: red Block. The two names side by side with the differing character highlighted, and "registered 3 weeks ago".
3. Real vendor, bank details changed 6 days ago: amber Escalate, "call the number on file".
4. Recently acquired subsidiary: amber, with the parent chain from the registry.
5. Flip the switch to "Ordinary agent": the same payment, and the outbound log turns red wherever the amount, bank details and payer appear.
6. End on the counts: amount exposures (PayGate 0, ordinary agent N), fraud cases caught, false alarms on clean payments.

Three things on screen, nothing else: the verdict card (Real / Healthy / Who you think it is), the "what the agent saw" panel, the outbound-call log.

## Scope for a one-hour build

**In:** synthetic vendor master (about 20 vendors), 6 scripted payments, splitter, verifier with one live registry plus cached fixtures, code gate, one page, the "Ordinary agent" switch, outbound log.

**Out:** proving who owns a bank account, credit scores, invoice PDF parsing, ERP integration, sign-in, sanctions lists (stretch).

Proposed stack, fastest path: Python 3.11+, `uv`, FastAPI, one static `web/index.html` (the same shape as our earlier prototype, which is not in this repo).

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

## Open decisions

| Decision | Recommendation |
|---|---|
| Does check depth depend on the amount? | No. Same checks for every payment |
| Which registry is live in the demo? | GLEIF, because it needs no key |
| What is the model's job? | Match the name to a registry record and write the reasons. Nothing else |

## Working rules for agents in this repo

- All data is synthetic except public registry records. No real invoices, no real bank details.
- Test the privacy claim, do not assert it: search the outbound log for each payment's amount and bank details; the count must be 0.
- Not found means Escalate.
- Keep the status brackets when a fact from this file is reused in a pitch or a slide.
- No secrets in git. Keys come from the environment.
- Keep it one-hour sized: one server file, one page, fixtures.
