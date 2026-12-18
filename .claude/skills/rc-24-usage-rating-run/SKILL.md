---
name: rc-24-usage-rating-run
description: "Use when demoing metered usage end to end: record usage into past periods on a backdated usage anchor asset, orchestrate aggregation and tier rating, and read back overage ready to invoice. Not for usage product setup (use RC-21)."
---

# RC-24 Usage · Usage Rating Run (record usage → rate → overage ready to bill)

> **Status (as reported by the source recipe, not re-run here): validated** on a QuantumBit admin demo org (Release 264, Dec 18 2026). Two months of usage on a QuantumBit Database asset were recorded, aggregated, rated by tier and turned into billable overage. It adds **no configuration**: it uses the shipped usage resources, rate cards, rating procedures and the QB usage tier's orchestration flow.
> Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0), usage consumption and rate management, reviewed 05fd64ac. Rewritten for this recipe.

## Overview
The demo story is: a customer's metered product records usage, Revenue Cloud aggregates and rates it by tier, and the overage shows up ready to invoice.

1. A **usage anchor asset**, backdated so that past monthly periods exist. Build it with RC-67's script.
2. **Record usage** into **past, closed** periods.
3. **Orchestrate**: aggregate into usage summaries, rate into ratable summaries with the tier rate, and create liable summaries and billing-period items (*Ready for Invoicing*).
4. **Read back** the rated amounts.

This extends RC-21 (usage product setup) with the runtime story.

Use AskUserQuestion at conflicts (an existing anchor asset on the account) and before anything destructive. Subagent-run steps can't ask the user: stop and report.

## ⚠ Two rules you can't undo
1. **Record usage before a period is orchestrated.** The first orchestration (including the org's **daily scheduled run**, `RLM_OrchestrateUsageManagement`, at 00:00 UTC) closes every past period on the asset. A closed summary never reopens: journals recorded afterwards stay *Pending* forever, with no error. **Build the asset and record usage in the same session, before midnight UTC.**
2. **Use a past period only.** The current period doesn't settle until it ends, so usage booked into it shows as in progress with no rating.

Record usage against the **anchor** asset, never against a commitment product.

## Prerequisites
- A QuantumBit org with the usage tier: usage anchor products (e.g. **QB-DB** QuantumBit Database), `ProductUsageResource` rows (UR-CPUTIME, UR-DATASTORAGE, UR-DATAXFR), rate cards, and the classes `RLM_UsageUploaderController` and `RLM_UsageOrchestrationController`.
- An account with a shipping address and a contact (see RC-67).

## Files
- `record_usage.apex`: records usage for chosen past months, with a multiplier for the overage month. It refuses current or future periods.
- `orchestrate.apex`: starts the orchestration.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
sf data query -o "$ORG" -q "SELECT StockKeepingUnit, Name, UsageModelType FROM Product2 WHERE UsageModelType = 'Anchor'"
sf data query -o "$ORG" -q "SELECT Product.StockKeepingUnit, UsageResource.Code FROM ProductUsageResource WHERE Product.StockKeepingUnit = 'QB-DB' AND Status = 'Active'"
sf data query -o "$ORG" -q "SELECT ApiName, IsActive FROM FlowDefinitionView WHERE ApiName = 'RLM_OrchestrateUsageManagement'"
sf data query -o "$ORG" -q "SELECT COUNT() FROM Asset WHERE Product2.StockKeepingUnit = 'QB-DB' AND Account.Name = '<ACCOUNT>'"
```
Use an account with **no existing QB-DB asset**, so that summaries and buckets can't be confused.

## Build

### Step 1: Build the backdated anchor asset
Use RC-67's `build_history.py` (owned by RC-67) with one item, for example `{"account":"Global Media","skus":["QB-DB"],"selling_model":"Term Annual","started_days_ago":200}`. Then confirm the entitlement buckets exist and that **no** usage summaries exist yet:
```bash
sf data query -o "$ORG" -q "SELECT COUNT() FROM UsageEntitlementBucket WHERE CreatedDate = TODAY"
sf data query -o "$ORG" -q "SELECT COUNT() FROM UsageSummary WHERE Asset.Product2.StockKeepingUnit = 'QB-DB' AND Account.Name = '<ACCOUNT>'"
```

### Step 2: Record usage (immediately)
Put the asset id into `${CLAUDE_SKILL_DIR}/record_usage.apex` (copy it to a scratch folder first) and run it:
```bash
sf apex run -o "$ORG" -f record_usage.apex
sf data query -o "$ORG" -q "SELECT Status, COUNT(Id) n FROM TransactionJournal WHERE UsageType = 'UsageManagement' GROUP BY Status"
```
Expect one *Pending* journal per resource per month.

### Step 3: Orchestrate
```bash
sf apex run -o "$ORG" -f orchestrate.apex
```
Wait about 2 minutes, then check that no journals are pending and see which jobs are running:
```bash
sf data query -o "$ORG" -q "SELECT COUNT() FROM TransactionJournal WHERE Status = 'Pending' AND UsageType = 'UsageManagement'"
sf data query -o "$ORG" -q "SELECT BatchJobDefinitionName, Status FROM BatchJob WHERE CreatedDate = TODAY ORDER BY CreatedDate DESC LIMIT 10"
```
The chain runs a sequence of batch jobs: Create Empty Summaries, Process Consumption Overages, Create Ratable Summary, Retrieve Net Unit Rates, then `Create_Liable_Summary_v4`. Key your wait on job **status**, not job names, because the names change between releases. The liable-summary job can run for many minutes in an org with many summaries; read your asset's rows rather than waiting for it to finish.

## Verify
```bash
sf data query -o "$ORG" -q "SELECT UsageResource.Name, StartDateTime, ConsumptionUnits, DebitedUnits, OverageUnits, Status FROM UsageSummary WHERE AssetId = '<ASSET_ID>' AND ConsumptionUnits > 0 ORDER BY StartDateTime"
sf data query -o "$ORG" -q "SELECT UsageResource.Name, StartDateTime, TierQuantity, NetUnitRate, TotalAmount, Status FROM UsageRatableSummary WHERE AssetId = '<ASSET_ID>' AND TierQuantity > 0 ORDER BY StartDateTime"
sf data query -o "$ORG" -q "SELECT UsageResource.Name, StartDateTime, TotalUsedQuantity, OverageQuantity, OverageAmount, Status FROM UsageBillingPeriodItem WHERE AssetId = '<ASSET_ID>' AND TotalUsedQuantity > 0 ORDER BY StartDateTime"
```
Validated run (QB-DB on Global Media, asset from 2026-06-01):

| Period | Resource | Used | Tier rate | Rated amount | Billing-period item |
|---|---|---|---|---|---|
| Oct 2026 (×1) | Data Storage | 50 TB | 15.00 | 750 | Ready for Invoicing |
| Oct 2026 (×1) | Compute Time | 5,000 min | 0.005 | 25 | Ready for Invoicing |
| Nov 2026 (×3) | Data Storage | 150 TB | **18.00** (higher tier) | 2,700 | Ready for Invoicing |
| Nov 2026 (×3) | Compute Time | 15,000 min | **0.006** | 90 | Ready for Invoicing |

That's 775 of overage for October and 2,790 for November. This is the talk track: tiered rates move with volume. The whole amount rated as overage (`DebitedUnits` 0) because QB-DB carries no included grant on these resources.

## Undo (draft, untested: run on a scratch org before relying on it)
There is no clean undo. Usage records have circular delete constraints, and closed periods can't be reopened. Treat the asset and its usage as permanent demo history. To re-run, use a fresh account (confirm the account choice with the user via AskUserQuestion). Don't delete usage, summary or journal records by hand.

## Troubleshooting and background
When a step fails, or for background, read [reference.md](reference.md).
