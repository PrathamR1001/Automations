# Case Study: Enquiry to Quotation Pipeline

**A reference implementation** — built end-to-end in n8n against sample data for
a fabrication/trading business in India. Not a deployed client project. No
client name, quote, figure or result below is real, and none is implied to be.
Every company, person and price in the demo data is invented.

## Problem

A small fabrication or trading business receives enquiries through a web form and
by email. Turning one into a quotation means reading it, looking up rates for
each item, computing GST with the right interstate treatment, typing it into a
template, checking it, emailing it, and chasing it a few days later. The person
doing this is usually also the person running the business.

The work is repetitive and rule-based, which makes it an obvious automation
candidate. What makes owners hesitate is not the automation itself but three
specific failure modes, all of which are worse than doing nothing:

1. A wrong price reaching a customer with the owner's name on it.
2. An automated follow-up landing underneath a conversation a human is already
   having.
3. An enquiry disappearing silently, never to be heard about again.

The brief this was built to was therefore not "automate quoting" but "automate
everything up to the decision, and make the three failure modes structurally
difficult."

## Built

20 n8n workflows, 160 nodes, over one Google Sheet. Google Sheets as the record,
Google Drive for the PDFs, Gmail for the email, nothing paid, and deliberately no
AI anywhere in the pricing path.

**The pipeline** — an orchestrator (`DEMO-Spine`) calling six stages in sequence:
validation, registration, pricing, quotation build, approval request, and — only
after a human clicks — send and schedule. A seventh stage follows up once, three
days later, if the customer hasn't replied.

**Pricing** matches each requested line item against a price-list tab by
substring, computes line totals and a configurable GST rate, and applies the
correct split — CGST/SGST where buyer and seller share a state, IGST where they
don't — then renders a grand total and the amount in words for the PDF.

**Quotation build** copies a template spreadsheet tab, writes the buyer block,
up to three line items and the tax breakdown into it, exports the result as a
PDF, files it in Drive, and writes the quote number and PDF link back onto the
enquiry row.

**Six safety controls**, which were the majority of the build effort and the
actual point of the exercise:

- **A human approval gate.** The approval stage emails the owner, never the
  customer. The send stage runs only on a signed Approve click, and re-checks
  the enquiry is still awaiting approval before sending — so a link clicked
  twice, or clicked late, cannot send a duplicate.
- **A reply circuit breaker.** A workflow polls the inbox; a reply from any
  address on the Register pauses that enquiry and marks it `REPLIED`. The
  follow-up skips paused enquiries.
- **Manual takeover on every enquiry.** A signed link on every dashboard row —
  not only the failed ones — pauses automation and records that a person has it.
- **Failure routing to a person.** Any stage returning a failure marks the
  enquiry `NEEDS_A_PERSON` with a reason, leaves every other field intact, and
  raises an alert. There is no path that leaves an enquiry half-processed.
  Alerts are deduplicated by enquiry + stage + message, so one recurring fault
  does not bury the inbox.
- **Refusal to price what it doesn't know.** An unmatched item is recorded as
  unmatched and handed to a person, never estimated or quietly dropped.
- **A header guard.** Every workflow that reads the sheet first compares its
  headers against the columns it expects and aborts naming the exact mismatch,
  so a renamed column fails on step one rather than writing the delivery date
  into the rate column.

**Three engineering decisions** worth calling out:

- **Column-scoped writes.** Each stage writes only the columns it owns. Stage 4
  physically cannot overwrite what stage 2 recorded, which removes a whole class
  of partial-update corruption.
- **Signed action links.** Approve, Take Over and Simulate links carry an
  HMAC-SHA256 token bound to that enquiry and verified server-side, so a link
  cannot be edited to act on a different enquiry.
- **Config in a sheet tab, not in the workflows.** Owner email, GST rate,
  follow-up delay, seller identity, template and folder IDs all live in one
  `Config` tab. Changing the business, not the automation, is a sheet edit.

## Result

Stated as what the implementation does by construction, and what a reviewer can
confirm for themselves in about ten minutes — not as production metrics, because
there is no production use to report.

| Claim | How to check it |
|---|---|
| Nothing reaches the customer without a human click | Submit the form. A quotation PDF and Approve link arrive for the owner; the enquiry sits at `AWAITING_APPROVAL` indefinitely, and the customer address receives nothing. |
| An approval cannot fire twice | Click Approve, then click it again. The second click is refused; no second email. |
| A failure is never silent and never lossy | Click **Break it** on any enquiry. It lands on `NEEDS_A_PERSON` with a reason, every other field intact, an alert email sent, and a row in `Error_Log` naming the workflow, node, message and what the user saw. |
| The automation yields to a human | Reply to a quotation from the customer address. That enquiry is paused with `Customer replied` and the follow-up skips it from then on. Or click **Take Over** on any row. |
| Unpriceable items are escalated, not guessed | Submit an enquiry for something absent from `Price_List`. It is recorded as unmatched and routed to a person; no number is invented. |
| A schema change fails loudly | Rename a Register column. The next run aborts naming that exact column instead of writing to the wrong field. |
| Three-day follow-up works | Click **Simulate 3 days** on a sent enquiry rather than waiting three days. |

The repeatable demo path is scripted in
[demo-script-15s.md](demo-script-15s.md) and
[demo-script-90s.md](demo-script-90s.md). Setup is in [SETUP.md](SETUP.md).

## Scope and limitations

Stated plainly, because a reference implementation that hides its edges isn't
useful to assess.

- **Local by design.** Webhook URLs point at `localhost`; nothing is exposed to
  the internet and no tunnel or domain is configured.
- **Three line items.** The Register and the quotation template carry `item1`
  through `item3`. More would mean widening both.
- **Substring price matching.** Effective for a short, distinctive catalogue;
  it is not fuzzy matching, and it is not an AI interpreting a vague enquiry.
  Unmatched items are escalated rather than guessed, which is the intended
  trade-off.
- **Google Sheets as the datastore.** Right for a business that wants to open the
  record and edit it, and for keeping the whole system inspectable. It is not
  right at high enquiry volume — API quotas and row-level concurrency become the
  limit, at which point the same pipeline wants a real database behind it.
- **GST handling covers the common case** — a single rate per quotation and the
  intra/inter-state split. It is not a full tax engine.
- **The quotation template is yours to supply.** The build stage writes to
  specific ranges; a different template means adjusting those ranges.
