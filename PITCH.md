# PayGate: 90-second demo pitch

About 210 spoken words, which leaves roughly 10 seconds for clicks. One person talks, one person drives.

## Before you start

- Open http://localhost:8010 in a wide window (three columns side by side) and reload, so the queue dots are grey.
- The page opens on **Lovable AB**, already checked. Each click calls the registries live and takes 3 to 4 seconds: keep talking while it loads.
- Stay in **PayGate** mode until the switch moment.

## Script

| Time | On screen | Say |
|---|---|---|
| 0:00 | Queue, Lovable AB approved | "An invoice arrives from Lovable, a vendor we pay every month. Checking the company behind an invoice properly means several websites, so on routine payments it gets skipped. Fake vendors and swapped bank details cost about three billion dollars in losses reported to the FBI last year." |
| 0:18 | Point at the locked fields on the right | "An AI agent can do the check in seconds. But agents get handed the whole invoice. PayGate splits it first: the agent sees the supplier's name, country and registration numbers. The amount, bank details and invoice lines never leave." |
| 0:33 | Click **Lovabel AB** | "Same invoice, one letter changed. Blocked: the official EU record says this VAT number belongs to Lovable, not Lovabel." |
| 0:43 | Click **Lovable Foundation** | "This one is a real company, in Liechtenstein. Same name, different company, different bank account: hold and call." |
| 0:53 | Flip the switch to **Ordinary agent** | "Now the usual way. Same verdict, but the amount, the bank account and the invoice lines are inside the model's prompt. Five private fields, gone." |
| 1:04 | Flip back to **PayGate** | "PayGate: zero." |
| 1:07 | Scroll down to the four tiles | "Twenty-nine invoices on real companies, checked live against official registries. All sixteen fakes stopped. Zero private fields sent out, against a hundred and fifty-one. And when an attacker hides instructions in the company name, none get approved, because the model only gathers evidence. Code decides." |
| 1:24 | Stay on the tiles | "PayGate: the check treasury skips, in seconds, without showing an agent the money." |

## If something goes wrong

- **No wifi or a registry is down:** the check falls back to the saved answer and the log says so. Say "saved answer" instead of "live".
- **The EU VAT service is busy:** the check asks three times, then carries on without it and says so. Click the invoice again.
- **Running long:** drop the Lovable Foundation line (0:43) and flip the switch on Lovabel instead.

## If asked

- **"This exists" (Trustpair, nsKnox, payee-name checks):** those confirm who owns a bank account. PayGate lets an agent do the company check without being handed the payment.
- **"Why a model at all?":** it matches a messy name to the right registry record and explains why. It cannot change a verdict.
- **"Are these real invoices?":** no. The companies and their registry facts are real; bank details and contents are invented. Real invoices are private.
- **"Is the test independent?":** no. Our own agents wrote the cases, without seeing the rules, and we fixed three things after the first run. On that first run all sixteen fakes were already stopped; one genuine invoice was wrongly blocked by a bug.
- **"What would fool it?":** a perfect copy of a real, active company we have never paid, under the first-payment limit. That needs proof of who owns the bank account, which is not built.

## Check before saying it on stage

- The three billion figure is the FBI's 2025 total for business email compromise ($3.046 billion, 24,768 complaints), taken from press coverage of the report. Open the report once to confirm.
- "A vendor we pay every month" is the demo story, not a fact about us.
- Lovable: the EU VAT check confirms a valid number held by "Lovable AB" in Stockholm. Lovable's own pages name other entities too ("Lovable Labs Sweden AB", "Lovable Labs Incorporated"). Say "Lovable AB, as the EU VAT register has it", not "Lovable's invoice".
- If one of us has seen a payment approved on trust, or a request to change a supplier's bank details, open with that story instead of the first sentence.

