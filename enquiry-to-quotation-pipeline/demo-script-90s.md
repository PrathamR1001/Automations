# Demo Script — 90 Seconds (Full Walkthrough)

Goal: show the whole pipeline once, then deliberately attack it three times. The
first thirty seconds earn attention; the last sixty are what actually sell it,
because they answer "what happens when it goes wrong" before the viewer asks.

**Before recording:** run **Reset** so the dashboard has sample enquiries at
different stages. Have four tabs ready — intake form, dashboard, owner inbox,
and the Google Sheet. Have the Register scrolled so the status column is visible.

---

## 0:00–0:08 — The problem, on the sheet

Open on the Google Sheet `Register` tab, scrolling slowly across the status
column: `NEW`, `PRICED`, `AWAITING_APPROVAL`, `SENT`.
> "Every enquiry this business has ever had, and exactly what happened to each
> one. One row, start to finish."

## 0:08–0:20 — Enquiry in

Cut to the intake form. Fill two line items and submit.
Cut to the dashboard; the new row appears as `NEW`, then `PRICED`.
> "Customer sends an enquiry. It's validated, logged, and priced against the
> price list — no guessing, no AI inventing a number."

## 0:20–0:35 — The quotation

Cut to the owner's inbox; open the email. Show the PDF: buyer block, line items,
GST split, grand total, amount in words. Then show the **Approve** button.
> "Fifteen seconds later there's a finished quotation. It went to the owner, not
> the customer."

Cut to the dashboard: status **Awaiting approval**.
> "And it stops. Nothing goes out until a person says so."

## 0:35–0:45 — Approve

Click **Approve**. Show the confirmation page, then the dashboard row flipping to
`SENT`, then the customer's inbox receiving the quotation.
> "One click. Now it's sent, and a follow-up is scheduled for three days out."

Click **Approve** a second time. Show it being refused.
> "Clicked twice, it refuses. The customer doesn't get two quotations."

## 0:45–1:00 — Attack 1: the customer replies

From the customer address, reply to the quotation. Cut to the dashboard; that
row shows paused, `Customer replied`.
> "The customer writes back — and the automation shuts up. No 'just following
> up!' underneath a real conversation. That's the one that loses deals."

## 1:00–1:15 — Attack 2: break it

Click **Break it** on a row. Show:
1. the row at `NEEDS_A_PERSON` with a reason, **every other field still intact**;
2. the alert email arriving — naming workflow, node, message;
3. the `Error_Log` tab with the matching row.
> "When something fails, nothing is lost and a person is told. The enquiry you
> never hear about again is the expensive one."

## 1:15–1:25 — Attack 3: rename a column

In the sheet, rename a Register column header. Re-run anything. Show the error
naming that exact column.
> "And if someone edits the spreadsheet, it refuses to run rather than writing
> the delivery date into the price column."

Rename it back.

## 1:25–1:30 — Close

Cut to the dashboard, whole board visible, statuses spread across the stages.
> "Everything a person would type, automated. Nothing a person should decide."

---

## Shot list

1. Register tab, status column
2. Intake form → submit
3. Dashboard: `NEW` → `PRICED`
4. Owner inbox: email → PDF → Approve button
5. Dashboard: `AWAITING_APPROVAL`
6. Approve click → confirmation → `SENT` → customer inbox
7. Second Approve click → refused
8. Customer reply → dashboard shows paused
9. Break it → row + alert email + `Error_Log`
10. Header rename → guard error
11. Dashboard, full board

## Notes

- **Keep the three attacks.** If the video has to be cut, cut the pipeline
  explanation, not the failure handling — a viewer can imagine automation
  working, and cannot imagine it failing safely.
- **Don't narrate the n8n canvas.** Nobody buying this reads node graphs. The
  sheet, the inbox and the dashboard are the interface.
- If anything genuinely breaks mid-take, keep the footage — a real failure
  landing on `NEEDS_A_PERSON` with an alert is a better demo than a scripted one.
