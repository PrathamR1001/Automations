# Setup Guide — Enquiry to Quotation Pipeline

This guide assumes you have never seen these workflows before. It covers what to
install, which credentials to create, how the Google Sheet is built for you, the
handful of values you need to fill in, and how to confirm your first enquiry made
it all the way through.

Budget about 30 minutes for the first run-through. Most of it is clicking
"select credential" in n8n.

The system is 20 n8n workflows over one Google Sheet:

| Group | Workflows |
|---|---|
| **Spine** (runs in order) | `DEMO-Spine` → `DEMO-Validate` → `DEMO-Register` → `DEMO-PriceMatch` → `DEMO-BuildQuote` → `DEMO-RequestApproval` → `DEMO-ApproveReceiver` → `DEMO-SendAndSchedule` → `DEMO-FollowUp` |
| **Safety** | `DEMO-CircuitBreaker`, `DEMO-TakeOver`, `DEMO-HandleFailure`, `DEMO-ErrorAlert`, `DEMO-HeaderGuard` |
| **Demo controls** | `DEMO-BreakIt`, `DEMO-Simulate3Days`, `DEMO-DashboardReset`, `DEMO-Reset` |
| **Scaffolding** | `DEMO-DashboardData`, `DEMO-Setup` |

---

## 0. What the JSON files are, and what's been removed

The 20 files in [workflows/](workflows/) are **sanitized exports**. Replaced with
placeholders:

| Placeholder | What it was |
|---|---|
| `YOUR_SHEET_ID` | the Google Sheet holding every enquiry |
| `YOUR_TEMPLATE_SHEET_ID` / `YOUR_TEMPLATE_SHEET_GID` | the quotation template spreadsheet, and the tab within it |
| `YOUR_DRIVE_FOLDER_ID` | the Drive folder the quotation PDFs are filed in |
| `YOUR_CREDENTIAL_ID`, `"Your Google account"`, `"Your HMAC signing credential"` | n8n credential references |
| `you@example.com` | owner / alert / seller email addresses |
| `your-secret-reset-path` | the non-public webhook path the reset runs on |
| `YOUR_GSTIN`, `YOUR_PHONE`, `YOUR_SELLER_STATE` | seller identity on the quotation |
| `WORKFLOW_ID_DEMO_*` | n8n's internal IDs for the workflows that call each other |

Also stripped: n8n instance and version identifiers, per-node webhook IDs,
execution/pinned data, and saved trigger state (the inbox-poll cursor). No
credential values were ever in these files — n8n keeps those encrypted on your
own instance and does not include them in an export.

Nothing in the workflow logic was modified.

---

## 1. Prerequisites

- **n8n** — self-hosted (Docker or npm) or n8n Cloud. Built and tested on
  self-hosted.
- **A Google account** with Sheets, Drive and Gmail. A throwaway account is fine
  and recommended, since the pipeline sends email.
- Anywhere to serve two static HTML files — Python 3 is enough, and
  `demo-site/serve.py` is included.

---

## 2. Credentials to create in n8n

Create these four under **Credentials → Add credential**, then note which is
which. You will select them by hand after importing.

| Credential type | Used by | Scopes / notes |
|---|---|---|
| **Google Sheets OAuth2** | almost every workflow | read + write |
| **Google Drive OAuth2** | `DEMO-BuildQuote` | needs permission to create files in your target folder |
| **Gmail OAuth2** | `DEMO-RequestApproval`, `DEMO-SendAndSchedule`, `DEMO-FollowUp`, `DEMO-ErrorAlert`, `DEMO-CircuitBreaker` | send + read (the circuit breaker reads unread replies) |
| **Crypto** | the eight workflows that sign or verify links | holds the HMAC signing secret — use a long random string, and **do not** change it after enquiries exist, or previously issued Approve links will stop verifying |

Some Google Sheets nodes here call the Sheets REST API directly over HTTP rather
than through the Sheets node; they use the same Google Sheets OAuth2 credential
via n8n's "Predefined Credential Type" option. Nothing extra to create.

---

## 3. Import the workflows

Import all 20 files from [workflows/](workflows/). They are numbered in pipeline
order; the order you import them in does not matter.

Then do three passes over them:

**Pass 1 — credentials.** Every node showing `YOUR_CREDENTIAL_ID` needs your own
credential selected from the dropdown. Fastest route is to open each workflow and
look for the red credential warnings.

**Pass 2 — sub-workflow references.** Workflows that call other workflows show a
placeholder naming the target, e.g. `WORKFLOW_ID_DEMO_HEADERGUARD`. Open each
"Execute Sub-workflow" node and select the matching imported workflow:

| In this workflow | Re-point to |
|---|---|
| `01-demo-spine` | DEMO-Validate, DEMO-Register, DEMO-PriceMatch, DEMO-BuildQuote, DEMO-RequestApproval, and DEMO-HandleFailure (four separate nodes, one per failure branch) |
| `02-demo-validate`, `03-demo-register`, `04-demo-price-match`, `05-demo-build-quote`, `09-demo-follow-up` | DEMO-HeaderGuard |
| `07-demo-approve-receiver` | DEMO-SendAndSchedule |
| `12-demo-break-it`, `14-demo-handle-failure` | DEMO-ErrorAlert |
| `13-demo-simulate-3-days` | DEMO-FollowUp |
| `18-demo-dashboard-reset` | DEMO-Reset |

**Pass 3 — error workflow.** In each workflow's **Settings → Error Workflow**,
select `DEMO-ErrorAlert`. It is already set on 19 of them, but import may leave it
pointing at the placeholder. This is what turns an unhandled crash into an email
rather than a silent stop.

---

## 4. Create the Google Sheet

Run **`DEMO-Setup`** once, manually. It will:

1. Create a new spreadsheet.
2. Add the five tabs — `Register`, `Price_List`, `Config`, `Error_Log`,
   `Dashboard_Cache`.
3. Write all column headers, including the 51 Register columns.
4. Seed the `Price_List` and `Config` tabs.

It tracks whether it has already run in an n8n Data Table (`DEMO_Setup_State`),
so running it twice will not duplicate anything.

Its final output includes the new `spreadsheetId` and a link. **Keep that ID** —
it is the next step.

Leave `DEMO-Setup` deactivated afterwards. It is a one-shot provisioner, not part
of the pipeline.

### The five tabs

| Tab | Holds |
|---|---|
| `Register` | one row per enquiry, 51 columns — the single record of everything that happened to it |
| `Price_List` | `item`, `rate`, `unit` — your catalogue |
| `Config` | `key`, `value` — all your settings |
| `Error_Log` | `time`, `leadId`, `workflow`, `node`, `message`, `executionLink`, `whatUserSaw` |
| `Dashboard_Cache` | `key`, `value` — dashboard counters |

---

## 5. Fill in your values

**In the workflows**, replace `YOUR_SHEET_ID` with the ID from step 4 (it appears
in 36 places across the files — a find-and-replace before importing is faster
than editing nodes, if you prefer).

**In the `Config` tab**, set these:

| Key | Set it to |
|---|---|
| `ownerEmail` | where approval requests go — i.e. you |
| `alertRecipient` | where failure alerts go |
| `sellerState` | your state, exactly as you'll write buyer states (this is what decides CGST/SGST versus IGST) |
| `sellerGSTIN`, `sellerPhone`, `sellerEmail` | your details, as they should appear on the quotation |
| `defaultGstRate` | e.g. `18` |
| `followUpDelayDays` | e.g. `3` |
| `quotesFolderId` | the Drive folder for quotation PDFs |
| `templateSourceSpreadsheetId`, `templateSourceSheetId` | your quotation template spreadsheet and the tab's gid |
| `secretResetPath` | a long random string — this is the webhook path that wipes and re-seeds the Register, so treat it as a password |
| `projectName` | appears in alert emails |
| `demoMode` | `true` while you're testing |
| `statusVocabulary` | leave as-is unless you rename statuses |

**A note on the sample data.** The seeded sample enquiries have a buyer state of
`Maharashtra`. Until you set `sellerState`, those rows will compute IGST
(out-of-state) rather than CGST/SGST. That is correct behaviour given mismatched
states — not a bug.

**Then add your catalogue** to `Price_List`. Items are matched against the
enquiry text by substring, so short distinctive names work better than long ones.

---

## 6. The quotation template

`DEMO-BuildQuote` copies a tab from a template spreadsheet, fills it in, and
exports it as PDF. You need to supply that template: a Google Sheet laid out like
your quotation, with named cells the workflow writes into.

Open `05-demo-build-quote.json`'s "Build Write Values Body" node to see exactly
which ranges it writes — buyer block, up to three line items, subtotal, tax split,
grand total, and amount in words. Build your template to match those ranges, or
adjust the ranges to match your template.

---

## 7. Serve the pages

```bash
cd demo-site
python serve.py        # or ./serve.sh
```

Then open <http://localhost:8080/index.html>.

If n8n is not on `http://localhost:5678`, edit `API_BASE` at the top of
`index.html` and `dashboard.html`.

### Webhook paths

| Path | Method | Workflow |
|---|---|---|
| `/demo-intake` | POST | DEMO-Spine |
| `/demo-approve` | GET | DEMO-ApproveReceiver |
| `/demo-takeover` | GET | DEMO-TakeOver |
| `/demo-simulate3days` | GET | DEMO-Simulate3Days |
| `/demo-breakit` | GET | DEMO-BreakIt |
| `/demo-dashboard` | GET | DEMO-DashboardData |
| `/demo-dashboard-reset` | POST | DEMO-DashboardReset |
| your `secretResetPath` | POST | DEMO-Reset |

`DEMO-Spine`'s webhook has a CORS allow-list (`allowedOrigins`). If you serve the
pages from anywhere other than `localhost:8080`, add that origin there.

---

## 8. Activate

Activate everything **except `DEMO-Setup`**. Two have their own schedules:

- `DEMO-FollowUp` — hourly. Looks for `SENT` enquiries past their follow-up date
  that aren't paused.
- `DEMO-CircuitBreaker` — polls Gmail for unread replies and pauses any enquiry
  whose customer has written back.

---

## 9. Confirm it worked

1. **Submit the intake form.** Within a minute you should get an email with a
   PDF quotation attached or linked, and an Approve link.
2. **Check the Register.** One new row, status `AWAITING_APPROVAL`, with a quote
   number, amount and PDF URL filled in.
3. **Do not click Approve yet.** Open the dashboard
   (<http://localhost:8080/dashboard.html>) and confirm the enquiry is listed as
   awaiting approval. This is the thing worth seeing: it will sit there
   indefinitely. Nothing has gone to the customer.
4. **Click Approve.** The row moves to `SENT`, `approvedAt` and `speedSeconds`
   fill in, `nextFollowupDue` is set three days out, and the customer address
   receives the quotation.
5. **Click Approve again.** It should refuse — the row is no longer awaiting
   approval. No second email.
6. **Click Break it** on any row. That row goes to `NEEDS_A_PERSON` with a
   reason, keeps every other field, and an alert email arrives. Check the
   `Error_Log` tab has the row.
7. **Click Simulate 3 days** on a `SENT` row. The follow-up sends immediately and
   the row moves to `FOLLOWED_UP`.
8. **Reply to a quotation** from the customer address. Within the poll interval
   that enquiry should be paused with `pausedReason: Customer replied`, and the
   follow-up will skip it from then on.

If step 1 produces nothing, check n8n's **Executions** tab first — a failed stage
will have written `NEEDS_A_PERSON` and a reason onto the row, and the reason is
usually the answer.

---

## Troubleshooting

**An error naming a column, e.g. "expected `quoteAmount` at position 12".**
That is `DEMO-HeaderGuard` doing its job: the sheet's headers no longer match
what the workflow expects. Restore the header row rather than editing the
workflow — the guard exists so a renamed column fails here instead of corrupting
data three stages later.

**"Nothing matched the price list."** Expected behaviour when an enquiry asks for
something not in `Price_List`. The enquiry is marked for a person; it is not
priced with a guess. Add the item to `Price_List`.

**Approve link says it's invalid.** Either the Crypto credential's secret changed
after the link was issued, or the row is no longer `AWAITING_APPROVAL`.

**Approve link works but no email arrives.** Check the Gmail credential's send
scope, and n8n's Executions tab for `DEMO-SendAndSchedule`.

**No alert emails on failure.** Settings → Error Workflow is not set to
`DEMO-ErrorAlert` on that workflow (pass 3 in step 3). Note that alerts are
deduplicated by enquiry + stage + message, so retriggering the identical failure
will not send a second email.
