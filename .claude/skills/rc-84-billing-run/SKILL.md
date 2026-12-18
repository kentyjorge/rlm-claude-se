---
name: rc-84-billing-run
description: "Use when a demo org has activated orders with billing schedules and needs invoices, payments, credit memos and an overdue mix. Not for billing setup or dashboards (RC-82)."
---

# RC-84 Billing · Billing Run (schedules → invoices → payments → credits)

> **Status: validated** upstream on a QuantumBit admin demo org (Release 264, Dec 18 2026); drafts here are untested in this repo. It adds **no configuration**: it uses the shipped billing treatments, legal entities, tax and the order-to-billing-schedule automation.
> Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0), billing setup and billing operations, reviewed 05fd64ac. The script is rewritten for this recipe.

Use AskUserQuestion at conflicts and before anything destructive. Subagent-run steps can't ask the user.

## Overview
In a QuantumBit org, **billing schedules are created automatically when an order activates** (one schedule and one schedule group per billable line, status *Ready for Invoicing*). This recipe turns them into a billing story:

1. **Generate** Draft invoices per schedule, with the invoice date set to the schedule's billing date, so older invoices fall due in the past (real overdue balances).
2. **Post** them. Posting calculates the actual tax.
3. Optionally **credit** part of an invoice (goodwill credit memo).
4. **Pay** in full or in part, or leave unpaid.

## Prerequisites
- Activated orders with billing schedules in *Ready for Invoicing*, for example from RC-67.
- An active legal entity and tax setup (the QB build ships both; the run taxed USD lines at 10%).
- Know your org's **payment application level** (Billing Settings): invoice (header) level or invoice line level. The script detects the level and handles both.
- Python 3 and the Salesforce CLI (`$ORG`, `$API_VERSION`).

## Files
- `billing_run.py`: the driver. Takes a dry-run flag and writes a JSON manifest. Reads `API_VERSION` from the environment.
- `plan.example.json`: the validated plan shape. Fill in the schedule ids from the Preflight query.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
sf data query -o "$ORG" -q "SELECT Id, BillingAccount.Name, NextBillingDate, TotalAmount, Status FROM BillingSchedule WHERE Status = 'ReadyForInvoicing' ORDER BY BillingAccount.Name"
sf data query -o "$ORG" -q "SELECT Name, Status FROM LegalEntity"
```
If there are no schedules, confirm the orders are **activated** and the order-to-billing-schedule automation is on. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Write the plan
One item per schedule:
- `pay`: `full`, `partial:<amount>` or `none`
- `credit`: an amount, or 0
- `invoice_date`: optional; defaults to the schedule's next billing date

For a collections demo, leave a few older invoices unpaid, pay one partially, and credit one.

### Step 2: Dry run, then run
Posted invoices, payments and credit memos are financial records and can't be deleted, so confirm with the user (AskUserQuestion) before the real run.
```bash
python3 -I "${CLAUDE_SKILL_DIR}/billing_run.py" --org "$ORG" --plan plan.json --dry-run
python3 -I "${CLAUDE_SKILL_DIR}/billing_run.py" --org "$ORG" --plan plan.json --manifest rc84-manifest.json
```

## Verify
```bash
sf data query -o "$ORG" -q "SELECT BillingAccount.Name, InvoiceNumber, InvoiceDate, DueDate, TotalAmountWithTax, Balance FROM Invoice WHERE CreatedDate = TODAY ORDER BY InvoiceNumber"
sf data query -o "$ORG" -q "SELECT CreditMemoNumber, Status, TotalAmountWithTax, TotalTaxAmount FROM CreditMemo WHERE CreatedDate = TODAY"
sf data query -o "$ORG" -q "SELECT Status, COUNT(Id) n FROM BillingSchedule GROUP BY Status"
```
Expect processed schedules to end *Completely Billed* and balances to match the plan.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Posted invoices, payments and credit memos are financial records: don't delete them.
1. Unapply a wrong credit memo (`POST /commerce/invoicing/credit-memo-inv-applications/{id}/actions/unapply`).
2. Void it (`POST /commerce/billing/credit-memos/{id}/actions/void`; this creates a balancing debit memo). A void is refused while the memo is still applied.
3. Void or credit a posted invoice instead of deleting it. Records from this run carry "RC-84" in credit descriptions; ids are in the manifest.

When a step fails, or for the API table, rules and validated results, read [reference.md](reference.md).
