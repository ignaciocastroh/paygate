# PayGate: 90-second demo pitch

About 200 spoken words, which leaves roughly 12 seconds for clicks. One person talks, one person drives.

## Before you start

- Open http://localhost:8010 in a wide window (three columns side by side) and reload, so the queue dots are grey.
- The first payment (Acme) is already checked when the page loads.
- Stay in **PayGate** mode until the switch moment.

## Script

| Time | On screen | Say |
|---|---|---|
| 0:00 | Queue, Acme approved | "A treasury analyst gets a request: wire 2.3 million dollars to Acme Supply Partners. Checking that company properly means several websites, so on routine payments it gets skipped. Fake vendors and swapped bank details cost about three billion dollars in losses reported to the FBI last year." |
| 0:18 | Point at the right panel: the locked fields | "An AI agent can do the check in seconds. But agents get handed the whole payment. PayGate splits it first: the agent sees the name, country and registration number. The amount, bank details and invoice never leave." |
| 0:33 | Click **Siemens AG** | "Real company, checked live against the global registry: approved." |
| 0:39 | Click **Acrne Supply Partners LLC** | "This one is blocked. R-N dressed up as M, registered three weeks ago." |
| 0:47 | Click **Nordhaven Logistics GmbH** | "A real vendor with new bank details: hold, and call the number on file." |
| 0:55 | Flip the switch to **Ordinary agent** | "Now the usual way. Same verdict, but the amount, the bank account and the invoice are inside the model's prompt. Six private fields, gone." |
| 1:06 | Flip back to **PayGate** | "PayGate: zero." |
| 1:09 | Scroll down to the four tiles | "Across eight payments: zero private fields sent out, against forty-two. All four bad payments stopped. And when an attacker hides instructions in the company name, none get approved, because the model only gathers evidence. Code decides." |
| 1:24 | Stay on the tiles | "PayGate: the check treasury skips, in seconds, without showing an agent the money." |

## If something goes wrong

- **No wifi:** the Siemens lookup falls back to a saved copy and the log says so. Say "saved copy" instead of "live".
- **Running long:** drop the Nordhaven line (0:47) and flip the switch on Acrne instead. Acrne also shows six private fields.

## If asked

- **"This exists" (Trustpair, nsKnox, payee-name checks):** those confirm who owns a bank account. PayGate lets an agent do the company check without being handed the payment.
- **"Why a model at all?":** it matches a messy name to the right registry record, for example "Siemens AG" to "Siemens Aktiengesellschaft", and explains why. It cannot change a verdict.
- **"Is the test independent?":** no. The eight payments and twelve attack names are ours, and only the Siemens lookup is a real registry call. The rest use invented records.

## Check before saying it on stage

- The three billion figure is the FBI's 2025 total for business email compromise ($3.046 billion, 24,768 complaints), taken from press coverage of the report. Open the report once to confirm.
- If one of us has seen a payment approved on trust, or a request to change a supplier's bank details, open with that story instead of the first sentence.
