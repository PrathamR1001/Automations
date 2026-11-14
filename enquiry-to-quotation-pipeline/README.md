# Enquiry to Quotation Pipeline

An n8n automation that takes a customer enquiry from a web form to a finished,
priced, GST-correct PDF quotation sitting in the owner's inbox awaiting one
click — and that will not send anything to the customer until that click
happens.

20 workflows, 160 nodes. Built against sample data for a fabrication/trading
business in India. **A reference implementation, not a deployed client project** —
every company, person, price and email address in it is invented.

## The problem

A small fabrication or trading business gets enquiries by web form and email.
Each one needs someone to read it, look up rates, work out GST, type a
quotation, check it, send it, and chase it three days later. That person is
usually also running the business, so quotes go out late, or go out wrong, or
don't go out.

"Automate the quoting" is the obvious fix and the one owners are rightly
nervous about, because the failure modes are specific and bad:

- a wrong price emailed to a customer under the owner's name;
- an automated "just following up!" landing underneath a real conversation a
  human is already having;
- an enquiry that silently falls down a hole and is never heard about again.

This pipeline is built around those three fears rather than around node count.
It does the reading, the lookups, the arithmetic, the formatting and the
chasing. It does not do the deciding.

## What this builds

A 20-workflow pipeline on Google Sheets (the record), Google Drive (the PDFs)
and Gmail (the email). No paid third-party services, no AI in the quoting path —
prices come from a price list, not from a model.

**The spine** — one orchestrator calling six stages in order, stopping the moment
any of them is unhappy:

| Workflow | Role |
|---|---|
| **DEMO-Spine** | Orchestrator: webhook intake, calls stages 1–5 in sequence, routes any failure to the shared failure handler |
| **DEMO-Validate** | Required fields, bot honeypot, and same-enquiry-within-24h duplicate detection — rejects *without* writing a row |
| **DEMO-Register** | Appends the enquiry to the Register sheet as `NEW`; writes only the fields known at intake |
| **DEMO-PriceMatch** | Matches each line item against the price list, computes line totals, GST rate, and the correct CGST/SGST vs IGST split; records unmatched items instead of estimating them |
| **DEMO-BuildQuote** | Copies the quotation template, fills it, exports PDF, files it in Drive, writes the quote number and PDF link back |
| **DEMO-RequestApproval** | Emails the **owner** a summary and an HMAC-signed Approve link; sets `AWAITING_APPROVAL` and stops |
| **DEMO-ApproveReceiver** | Verifies the signed link, re-checks the row is still awaiting approval, then releases stage 6 |
| **DEMO-SendAndSchedule** | Emails the PDF to the customer, records turnaround time, schedules the follow-up |
| **DEMO-FollowUp** | Hourly: one check-in on `SENT` enquiries past their follow-up date that aren't paused |

**The safety controls** — the part worth reviewing:

| Workflow | Role |
|---|---|
| **DEMO-CircuitBreaker** | Watches the inbox; a reply from any address on the Register pauses that enquiry and marks it `REPLIED` |
| **DEMO-TakeOver** | Signed link on every enquiry that pauses automation and records that a person has it |
| **DEMO-HandleFailure** | Any stage failure → `NEEDS_A_PERSON` + reason, every other field left intact, alert raised |
| **DEMO-ErrorAlert** | Shared error handler for all 20 workflows; deduplicates by enquiry + stage + message, logs to `Error_Log`, emails |
| **DEMO-HeaderGuard** | Compares sheet headers to what each workflow expects and fails with the exact mismatched column name |
| **DEMO-BreakIt** | Deliberately fails an enquiry on demand, so the failure path can be shown rather than described |
| **DEMO-Simulate3Days** | Brings the follow-up timer forward so the three-day behaviour is demonstrable immediately |

**Scaffolding:**

| Workflow | Role |
|---|---|
| **DEMO-DashboardData** | Serves the dashboard JSON: every enquiry, its status, and its signed action links |
| **DEMO-DashboardReset** / **DEMO-Reset** | Clears and re-seeds sample enquiries at different stages; reset runs on a secret path, not a public button |
| **DEMO-Setup** | One-shot provisioner: creates the Google Sheet, its five tabs and all column headers. Idempotent — safe to run twice |

See [SETUP.md](SETUP.md) for credentials and configuration, [case-study.md](case-study.md)
for what was built and how it was verified, and [workflows/](workflows/) for the
20 importable JSON files (sanitized — see the import note in SETUP.md about
reconnecting sub-workflow references).

## Architecture

```
  Intake form (demo-site/index.html)
        │  POST
        ▼
  DEMO-Spine ──────────────────────────────────► DEMO-HandleFailure
     │  (any stage returns ok:false, any stage)        │
     │                                                ▼
     │  1  DEMO-Validate ───── reject, no row    DEMO-ErrorAlert
     │  2  DEMO-Register ───── status: NEW        (dedup → Error_Log
     │  3  DEMO-PriceMatch ─── status: PRICED      → email owner)
     │  4  DEMO-BuildQuote ─── PDF → Drive              ▲
     │  5  DEMO-RequestApproval                         │
     ▼         │                                        │
  status: AWAITING_APPROVAL                        DEMO-BreakIt
            │                                    (demo: force a failure)
            │  owner clicks signed Approve link
            ▼
  DEMO-ApproveReceiver ──► DEMO-SendAndSchedule ──► status: SENT
                                   │                  (email to customer,
                                   │                   follow-up in 3 days)
                                   ▼
                            DEMO-FollowUp ──► status: FOLLOWED_UP
                                   ▲
                          DEMO-Simulate3Days (demo: fast-forward the timer)

  ── pause paths, available at every stage ──────────────────────────────
  DEMO-CircuitBreaker  (customer replied)   ─┐
  DEMO-TakeOver        (person steps in)    ─┴──► automationPaused = true

  ── read by every workflow that touches the sheet ──────────────────────
  DEMO-HeaderGuard  → throws on the exact mismatched column

  Google Sheet tabs: Register │ Price_List │ Config │ Error_Log │ Dashboard_Cache
```

## The safety controls, and why each exists

**Nothing reaches the customer until a person approves it.** Stage 5 emails the
owner, not the customer. Stage 6 only runs on an Approve click, and it re-checks
the enquiry is *still* awaiting approval first — so a link clicked twice, or
clicked a week late after someone edited the row, cannot send the same quotation
twice.

**The automation stops talking the moment a customer replies.** A reply from any
address on the Register pauses that enquiry immediately and marks it `REPLIED`.
The follow-up workflow skips paused enquiries.

**A person can take over any enquiry, at any time.** Every dashboard row has a
Take Over link, not just the broken ones — the owner can step in before there's
a problem, not only after.

**Failures tell a person instead of failing quietly.** A failed stage marks the
enquiry `NEEDS_A_PERSON` with the reason, leaves every other field intact, and
raises an alert. The pipeline never leaves an enquiry half-finished. Identical
repeated failures are grouped, so one broken thing sends one alert rather than
forty.

**Prices are never guessed.** An item that isn't in the price list is recorded as
unmatched and handed to a person. A plausible-looking wrong price is worse than
no price.

**A renamed column fails loudly on the first step.** Every workflow that reads
the sheet checks the headers first and stops with the exact mismatched column
name — rather than running on and writing the delivery date into the rate
column.

## Implementation notes

- **Each stage writes only its own columns.** Stage 4 cannot overwrite what stage
  2 recorded, so two stages can never corrupt each other's data.
- **Approve, Take Over and Simulate links are HMAC-SHA256 signed** and tied to a
  specific enquiry, verified before anything happens. A link cannot be edited to
  act on someone else's enquiry.
- **GST is computed, not typed**: line totals, configurable rate, and CGST/SGST
  for an in-state customer versus IGST for an out-of-state one, plus the amount
  in words for the PDF.
- **Every failure is logged with the enquiry, stage, node, message and what the
  user saw** in an `Error_Log` tab — not only in n8n's execution history.
- **Config lives in one sheet tab**, not in the workflows: owner email, GST rate,
  follow-up delay, seller details, template and folder IDs.

## Seeing it work

[`demo-site/`](demo-site/) is a dependency-free static intake form and dashboard
(`python serve.py`, or `./serve.sh`). The dashboard lists every enquiry with its
status and carries the three demo controls — Simulate 3 days, Break it, Reset —
so the behaviour above can be shown on the spot instead of described.

Webhook URLs point at `localhost`; nothing here is exposed to the internet.

See [demo-script-15s.md](demo-script-15s.md) and
[demo-script-90s.md](demo-script-90s.md) for the recorded walkthroughs.
