---
name: rc-67-transaction-renewal-history
description: "Use when a demo org needs sold, activated assets with back-dated renewal windows (quotes to orders to assets) before renewal, amendment or analytics demos. Not for configuration or billing."
---

# RC-67 Data · Transaction & Renewal History (quotes → orders → activated assets)

> **Status: validated** upstream on a QuantumBit admin demo org (Release 264, Dec 18 2026); drafts here are untested in this repo. It adds **no configuration**: it only drives what the QuantumBit build already ships.
> Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0): its quote-to-asset and renewal-bucket scripts, reviewed 05fd64ac. The script is rewritten for this recipe.

Use AskUserQuestion at conflicts and before anything destructive (deletes, deactivations, destructive deploys). Subagent-run steps can't ask the user.

## Overview
Lifecycle and analytics demos need **sold, activated assets with history**: renewals (RC-61/62), amendments (RC-63/64/64.1), dashboards (RC-80/81/83) and billing (RC-84). This recipe creates that history through the seller path, so every derived record (asset, state period, action, MRR) is platform-produced and never inserted directly:

1. Opportunity, resolving the price book entry by selling model and the billing treatment by name.
2. **Place Sales Transaction** (`/connect/rev/sales-transaction/actions/place`): quote plus lines, priced.
3. Wait for `Quote.CalculationStatus` to settle.
4. **`createOrdersFromQuote`**, the same action as the Create Order button. Wait for the order to price.
5. **Activate** (Order `Status` Draft → Activated). Wait for the assets.

Assets are **back-dated** so end dates land in the renewal windows: ≤30, 31–60, 61–90 and 91+ days from today. "New business" assets that started recently can be added too. Contract before order still applies; never write `Quote.EndDate` (use `RLM_EndDate__c` / `RLM_TermMonths__c`) and never DML quote or order lines directly.

## Prerequisites
- A QuantumBit org (Release 264) with the standard price book, selling models (for example **Term Annual**) and active billing treatments for the account currency (for example "Billing Treatment – USA – Advance").
- **Accounts must have a shipping address and at least one contact.** Activation fails with `FAILED_ACTIVATION … Enter the shipping address and bill to contact` otherwise. In the QuantumBit org the reseller accounts (Robot Resellers, Cloud Distributors) have neither, so leave them out. The script checks this before creating anything.
- One currency per plan item that has an active billing treatment (the QB build ships USD).
- Python 3 and the Salesforce CLI, authenticated to the org (`$ORG`, `$API_VERSION`).

## Files
- `build_history.py`: the driver. Takes a dry-run flag and writes a JSON manifest of every id it creates. Reads `API_VERSION` from the environment.
- `plan.example.json`: the validated plan (9 items + 1 pilot). Edit accounts, SKUs and windows to suit the demo.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
sf data query -o "$ORG" -q "SELECT Name, CurrencyIsoCode, ShippingCity, (SELECT Id FROM Contacts LIMIT 1) FROM Account WHERE ShippingCity != null"
sf data query -o "$ORG" -q "SELECT Name FROM BillingTreatment WHERE Status = 'Active' AND CurrencyIsoCode = 'USD'"
sf data query -o "$ORG" -q "SELECT Product2.StockKeepingUnit, Product2.Name, UnitPrice FROM PricebookEntry WHERE IsActive = true AND CurrencyIsoCode = 'USD' AND ProductSellingModel.Name = 'Term Annual' AND Product2.Type = null AND Product2.StockKeepingUnit LIKE 'QB-%'"
```
Pick simple (non-bundle), non-usage products. The validated plan uses QB-API, QB-API-PROD, QB-API-PREP, QB-API-GOVT, QB-FLO-STRT, QB-MSG-STRT and QB-DAT-GRPH. Check every item under Prerequisites; on a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Write the plan
Each item has:
- `label`
- `account` (exact name)
- `skus` (a list; more than one SKU means one multi-line quote)
- `selling_model` (a selling model **name**, for example `Term Annual`)
- `billing_frequency` (default `Annual`, matching the pricing term)
- `treatment` (name fragment, default `Advance`)
- `quantity`
- either `window` (`<=30`, `31-60`, `61-90`, `91+`) or `started_days_ago` (new business).

### Step 2: Dry run, then a pilot, then the full plan
Activated orders can't be deleted, so confirm the plan with the user (AskUserQuestion) before the pilot.
```bash
python3 -I "${CLAUDE_SKILL_DIR}/build_history.py" --org "$ORG" --plan plan.json --dry-run
python3 -I "${CLAUDE_SKILL_DIR}/build_history.py" --org "$ORG" --plan plan-pilot.json --manifest pilot.json   # one item
python3 -I "${CLAUDE_SKILL_DIR}/build_history.py" --org "$ORG" --plan plan.json --manifest rc67-manifest.json
```
The script keeps going past a failed item and records the error in the manifest. Fix the cause (usually an account without an address or contact), delete that item's draft order, quote and opportunity (ask first), then rerun only that item.

## Verify
```bash
sf data query -o "$ORG" -q "SELECT Account.Name, Name, LifecycleStartDate, LifecycleEndDate FROM Asset WHERE CreatedDate = TODAY ORDER BY LifecycleEndDate"
sf data query -o "$ORG" -q "SELECT Asset.Name, Quantity, StartDate, EndDate, Mrr FROM AssetStatePeriod WHERE Asset.CreatedDate = TODAY ORDER BY EndDate"
sf data query -o "$ORG" -q "SELECT Status, COUNT(Id) n FROM Order WHERE CreatedDate = TODAY GROUP BY Status"
```
Expect one asset per SKU per item, `LifecycleEndDate` inside each item's window, every order `Activated`, and a state period per asset with the expected quantity and MRR. **Quantity and MRR live on `AssetStatePeriod`, not `Asset`** (`Asset.Quantity` reads blank).

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) before deleting anything.
- Activated orders and their assets **can't be deleted**; treat them as permanent demo history.
- Before activation, a failed item's draft order, quote and opportunity can be deleted; ids are in the manifest. Records carry "RC-67" in the opportunity and quote names:
```bash
sf data query -o "$ORG" -q "SELECT Id, Name, StageName FROM Opportunity WHERE Name LIKE 'RC-67%'"
```

When a step fails, or for the rules, validated results and notes, read [reference.md](reference.md).
