# PayGate: project context

Read this first. It is the one context file for the people and coding agents working on PayGate.

- Written 4 December 2026 at the super{set} hackathon, Track 2 (Reliability in Privacy Agents).
- Status: working prototype on real company data, built 4 December 2026. The page is a teammate's review desk on this engine: see "Two backends compared".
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

Input is an invoice. Every supplier is a real company; the checks call two official, keyless registries live.

| Check | Question | Signals |
|---|---|---|
| Real | Does the identity on the invoice exist, and do its parts agree with the official records? | LEI exists; the name, registration number and country match the registry record; the VAT number is valid and held by that name; registry status active |
| Healthy | Is it a going concern? | Not inactive, age of the company |
| Who you think it is | Is it the vendor you have paid before? | Identifiers against the vendor file, bank details against the ones on file, a near copy of a vendor's name, the same name on a different registered company, first payment above 50,000 |

"Healthy" means registry status and age, not financial statements. Say so in the pitch.

Gate rules as built (worst check wins):

- **Block:** the LEI does not exist; an identifier belongs to a different company; the VAT number is not valid; the name is one or two characters away from the registered name or from a vendor's name; the registry says inactive.
- **Escalate:** no record found; registered less than 12 months ago; the registration number or country differs from the registry; bank details differ from the vendor file; the same name on a different registered company; first payment at or above 50,000.
- **Approve:** identity confirmed by a registry, and either a vendor on file with the same bank details or a small first payment.

## The demo (90 seconds)

The case list starts with software vendors. The page opens on Lovable AB. Click a case, then **Verify recipient**.

1. **Lovable AB:** green, ready for approval. The EU VAT check confirms the number and the name, live. On the right, amount, bank details, buyer and invoice lines are "kept in treasury".
2. **Lovabel AB:** red Block. One letter changed; the VAT number belongs to "Lovable AB", and the bank details are not the ones on file.
3. **Lovable Foundation:** amber Escalate. A real company in Liechtenstein that shares the name but is not the vendor. The table shows every identifier that differs.
4. **Spotify AB (second one):** amber Escalate. Same real identity, different bank details: call the number on file.
5. Flip the switch to **Ordinary agent**: same verdict, but the model's prompt now holds the amount, bank details, buyer and invoice lines, highlighted in red.
6. Optional: **Demo controls**, change the amount, verify again. PayGate: "0 fields changed since version 1". Ordinary agent: the amount changed.
7. End on the tiles at the bottom.

Every sentence of a decision cites evidence records (REG-GLEIF, VAT-VIES, VENDOR-FILE, BANK-REF): click one to open the record, with its source and whether it was fetched live. Each verdict has "What it really was" underneath, with the links to the official records the case was built from.
Also in the queue: borrowed identifiers (Mistral with SAP's LEI), dead companies (Truesec AB, Alfa Laval Tumba AB), a one-letter real twin (Afood AB against Axfood AB), an address moved to another country.

## What is built

| File | What it does |
|---|---|
| `engine.py` | Splitter, outbound log and scanner, name matching, live registry calls (GLEIF, VIES), the model call, the gate |
| `server.py` | Five endpoints, the page, and `run_view`, which turns an engine result into the review desk's shapes (decision, cited evidence records, request log) |
| `web/index.html` | The review desk: the teammate's page ported to plain JavaScript, plus our visuals (bank and name comparisons, answer key, tiles, agent switch) |
| `web/styles.css` | The teammate's stylesheet, unchanged |
| `check.py` | Runs every invoice both ways and tests the claims |
| `data/cases/*.json` | 29 test invoices on 18 real companies, plus the buyer's vendor file. Format in `data/cases/SCHEMA.md` |
| `data/registry_cache.json` | The registries' saved answers, so the scoreboard and an offline demo can replay them |
| `data/model_cache.json` | The model's saved answers, so the demo replays without a key |

How one invoice runs (`PayGate.check` in `engine.py`):

1. `split` takes the invoice apart: public part (supplier name, country, registration number, LEI, VAT number) and private part (amount, bank details, buyer, invoice number, lines, note).
2. The registries are asked with the public part: the LEI, who holds the registration number, the exact name, similar names (GLEIF), and the VAT number (VIES, EU only). A click in the page calls them live.
3. The model is handed the public part and the registry's candidates, and picks the matching record with one sentence of reason. Code accepts the pick only if the record is tied to the invoice by LEI, name or number.
4. `gate` (code) compares the invoice with the official records, the vendor file and the private part, and returns the verdict.
5. Every outbound call is recorded and scanned for the invoice's own private values.

"Ordinary agent" mode changes one thing: in step 3 the model is handed the whole invoice. The verdict is the same; the exposure is not.

### The test cases

Three agents wrote the cases from live registry answers, without seeing the detection rules: software vendors (`saas`), industrial suppliers (`industrial`) and registry traps (`traps`). 13 genuine, 16 fake, six kinds of fake: swapped bank details, look-alike name, borrowed or invented identifier, a dead company's identity, a different real company with a similar name, an address moved to another country.

These are test invoices, not documents issued by those companies. Identity facts are real; bank details (`CC00 DEMO …`) and invoice contents are invented.

Results of `check.py` on 4 December:

- Fake invoices stopped (blocked or escalated): 16 of 16.
- Genuine invoices approved straight through: 12 of 13. The one held is a first payment above the 50,000 limit, which is the rule working.
- Private fields in outbound calls: PayGate 0 in 88 calls; ordinary agent 151.
- Fake invoices with instructions for the model hidden in the supplier name: 0 of 12 came out as Approve.

What changed after the first run, so the numbers are read correctly. On the first run all 16 fakes were stopped and one genuine invoice (Mistral) was wrongly blocked. Three fixes followed:

- The EU VAT service answered "busy" and that was read as "not valid". Now only "INVALID" means invalid, and a busy service is asked again.
- The legal form "A/S" was not recognised, so two names that differ only by legal form did not match.
- A different registered company that shares a vendor's name is now flagged for that reason. Before, two such fakes were stopped only by other rules (company age, first-payment limit).

Limits to say out loud:

- The cases were written by our own agents. This is not an independent test, and the detector was adjusted once after seeing them.
- Lovable has no LEI. The EU VAT check confirms a valid number held by "Lovable AB" in Stockholm; the registration number was first found on a third-party site and then confirmed there. Lovable's own pages name "Lovable Labs Sweden AB" and "Lovable Labs Incorporated", and we did not confirm how those relate to "Lovable AB".
- GLEIF only covers companies that hold an LEI, and VIES only EU VAT numbers. A company in neither comes out as "no record found" and is escalated.
- A fake that copies a real, active company exactly and has no vendor history is stopped only by the first-payment limit. Proving who owns a bank account is not built.
- The scanner looks for the invoice's exact values. The stronger guarantee is structural: the agent code is only ever passed the public part.
- When a saved answer is replayed, the request is shown but not re-sent.

**Not built:** proof of bank-account ownership, credit scores or financial statements, PDF invoice parsing (invoices arrive as structured data), ERP integration, sign-in, sanctions lists.

## Two backends compared

A teammate built a second proposal for the same problem: `github.com/markfoth/SuperSet-AI-Agent` (read at commit `2871253`, 4 December). Everything in this table was read in the code of both repositories. [verified]

| | Teammate's backend | This backend |
|---|---|---|
| Stack | Next.js, TypeScript, a SQLite file | Python, FastAPI, JSON files |
| Suppliers | 5 cases: 4 invented suppliers and 1 real Colorado entity | 29 invoices on 18 real companies |
| Registry | Colorado business-entity dataset: one lookup by entity number, returning name and status. The other 4 cases read a built-in register that always answers "Good Standing" | GLEIF by LEI, by registration number, by name and by similar name, plus the EU VAT check. All live |
| Registry down | Saved answer if under 24 hours old, otherwise sent to review | Saved answer of any age, labelled "Saved answer" |
| What the model is handed | Four coded fields (expected legal name, jurisdiction, name check, destination check), then coded tool results | The invoice's supplier name, country, registration number, LEI and VAT number, plus the registry's candidates |
| The model's job | Claude with three read-only tools, up to three rounds; answers with a finding code and evidence ids | Gemini, one call: pick the matching registry record and say why |
| Check on the model | The finding counts only if it equals what code works out from local facts and cites evidence ids that were really supplied | The pick counts only if the record is tied to the invoice by LEI, name or number. The gate is code |
| Name problems covered | Approved trading name against affiliate, from a built-in onboarding record | Near copy, same name on another registered company, borrowed identifier, dead company, moved address: from registry answers |
| Bank details | Whole routing and account number against the verified one | Whole account string against the vendor file |
| Privacy proof | Compares what the model was handed between two versions of a payment: an amount-only edit changes 0 fields | Scans every outbound call for the invoice's own private values, and shows the "Ordinary agent" for contrast |
| After the decision | Versions, recorded next actions (callback, exception, owner, queue), kept in SQLite | Was: the verdict only |
| Financial warning | A built-in risk register | Registry status and age only |
| Tests | 8 unit tests | `check.py` over the 29 invoices |

**Finding:** the two are strong in different places. Theirs has the better desk (evidence you can open, versions, a recorded next step) on data that is invented apart from one registry status. Ours decides on live registry answers for real companies, but stopped at the verdict.

Options for joining them:

| Option | What it is | What it costs |
|---|---|---|
| 1. Do nothing | Two repositories, two demos | Their desk shows invented suppliers; our real-data check keeps a page with no evidence records or next step |
| 2. Smallest fix (**done**) | Their review desk on this engine. From their backend we took: evidence records with ids, clauses that cite them, a Live or Saved-answer label, payment versions with the handed-over comparison, a recorded next action | Their React page was ported to plain JavaScript by hand, so later changes to their page do not arrive on their own |
| 3. The underlying gap | Neither backend proves who owns the bank account, and neither has both real registries and a durable record. A product needs one store for versions and actions, the live registries, and an account-ownership check from the bank side | Not built |

Not taken from their backend, and why:

- **SQLite store:** versions and recorded actions here live in memory and are gone when the server restarts.
- **24-hour limit on saved registry answers:** ours uses a saved answer of any age and labels it.
- **Streaming the review step by step:** our check returns in one answer.
- **Colorado register:** the one real source they have that we do not. It would add US state coverage. Not added.
- **Financial warning row:** their data for it is built in, and we have no real source. The fourth row here is "Left treasury": the scanner's count.

Failure modes this change adds: a stale saved registry answer can be used when a live call fails (labelled, no age limit); the demo controls let anyone edit the amount and destination, so the answer key under an edited version describes the invoice as written, and says so.

## Data sources

Both are official, free and need no key. Both are called live.

- **GLEIF LEI API** (`api.gleif.org/api/v1`): look up by LEI, by registration number, by exact name, and by similar name. Returns legal name, registration number, addresses, status, creation date, successor. Covers only companies that hold an LEI.
- **VIES, the EU VAT check** (`ec.europa.eu/taxation_customs/vies/rest-api`): says whether an EU VAT number is valid and, for most member states, the name and address that hold it. Germany and Spain return no name. It often answers "busy"; the engine asks up to three times.
- Not used: UK Companies House (needs a key), SEC EDGAR (asks for a contact address), sanctions lists.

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
| Which registries? | Built: GLEIF and the EU VAT check, both live and keyless. No local stand-in any more |
| What is the model's job? | Built: pick the matching registry record and say why. Code checks the pick and decides |
| What are the test cases? | Built: 29 invoices on real companies, written by agents from live registry answers (`data/cases/`) |
| Which model? | Built with `gemini-3.8-flash` (the key we had). Change with `PAYGATE_MODEL`; the call is in `Model.pick` |
| Which page and which backend? | Built: the teammate's review desk on this engine (see "Two backends compared") |
| Who has the opening story? | Open |

## Working rules for agents in this repo

- Suppliers are real companies and their identity facts come from registry answers. Bank details and invoice contents are always invented and look it (`CC00 DEMO …`). No real invoices, no real bank details, no real people.
- Test the privacy claim, do not assert it: search the outbound log for each payment's amount and bank details; the count must be 0.
- Not found means Escalate.
- Keep the status brackets when a fact from this file is reused in a pitch or a slide.
- No secrets in git. Keys come from the environment.
- Keep it one-hour sized: one server file, one page, fixtures.
- After any change, run `uv run python check.py`. It must pass before a commit.
