---
name: rc-21-usage-based-products
description: "Use when creating a metered Revenue Cloud product with a plan fee, included allowance and tiered overage rates. Not for flat subscription products (use RC-20)."
---

# Usage-Based (Metered) Product in Revenue Cloud: Plan + Allowance + Tiered Overage

## Overview
Creates a metered subscription product in Revenue Cloud (Revenue Lifecycle Management). The customer pays a fixed monthly plan fee that acts as the minimum, gets an included monthly allowance of a usage resource, and is rated per unit for usage, using volume tiers. Usage is summed and rated monthly. Unused allowance rolls over and the allowance refreshes each month.

Worked example (from the source demo, a managed-print provider):

| Item | Example value |
|---|---|
| Sellable plan | "Black & White Cost-Per-Copy Plan", Term Monthly, $30/month |
| Usage resource | "Black & White Copies", counted in copies |
| Allowance | 4,000 copies per month, refreshes monthly, rolls over |
| Base rate | $0.008 per copy |
| Tiers | 1–2,000 → $0.008 · 2,001–5,000 → $0.010 · 5,001–10,000 → $0.012 |

Everything is created as **data records** (no metadata deploy). Create records strictly in the order below, because each step needs the Ids from earlier steps. Record every Id you create in a scratch file (e.g. `ids.json`).

## Prerequisites

### Required Connections
- Salesforce org (target org `$ORG`) with System Administrator access and Revenue Cloud / Revenue Lifecycle Management with Usage Management enabled. Alias below: `$ORG`.

### Other Requirements
- Standard price book Id → `{{PRICEBOOK_ID}}`: `SELECT Id FROM Pricebook2 WHERE IsStandard = true`.
- A **Term Monthly** ProductSellingModel (SellingModelType = TermDefined, PricingTerm 1, PricingTermUnit Months) → `{{PSM_TERM_MONTHLY_ID}}`.
- Base and Tier rate cards linked to the price book. Most RLM orgs ship them, so check first:
  `SELECT Id, Name, Type FROM RateCard` and `SELECT RateCardId, RateCardType FROM PriceBookRateCard WHERE PriceBookId = '{{PRICEBOOK_ID}}'`.
- The standard currency unit: `SELECT Id FROM UnitOfMeasure WHERE UnitCode = 'USD'` (class Code `CURRENCY`) → `{{UOM_CURRENCY_ID}}`.
- Default policies, if present (RLM orgs usually ship them), to reuse:
  - `SELECT Id, Name, RatingPeriod FROM RatingFrequencyPolicy`: want Monthly → `{{RATING_POLICY_ID}}`.
  - `SELECT Id, Name, OverageChargeable FROM UsageOveragePolicy`: want Yes → `{{OVERAGE_POLICY_ID}}`.
  - `SELECT Id, Name, Code, UsageAccumulationMethod, UsageAccumulationPeriod FROM UsageResourceBillingPolicy`: want Sum / Monthly → `{{AGGREGATION_POLICY_ID}}`.
- Values to collect from the user (or use the worked example):
  - Plan name/SKU `{{PLAN_NAME}}`/`{{PLAN_SKU}}` and monthly fee `{{PLAN_MONTHLY_FEE}}`.
  - Resource name/code `{{RESOURCE_NAME}}`/`{{RESOURCE_CODE}}`.
  - Allowance `{{ALLOWANCE_QTY}}`, base rate `{{BASE_RATE}}`, and the tier table.
  - Product category `{{CATEGORY_ID}}`.
- Use the `sf-metadata` skill for general command patterns and `browser automation (Claude in Chrome or the Playwright MCP)` only for optional UI checks.

All commands are `sf data create record --sobject <Object> --values "<Field=Value ...>" --target-org "$ORG" --json`. Take the new Id from `.result.id`. Query before creating anything, so you reuse existing records rather than duplicating them.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Unit of measure for the usage resource
Reuse an existing count class if present: `SELECT Id, Name, Code, Type, BaseUnitOfMeasureId FROM UnitOfMeasureClass WHERE Type = 'Usage'`. Otherwise create a class plus a base unit, then link the base unit back to the class:
```bash
sf data create record --sobject UnitOfMeasureClass --values "Name='Quantity' Code='QTY01' Type='Usage' Status='Draft' Description='Discrete counts (meters)'" --target-org "$ORG" --json      # -> UOM_CLASS_ID
sf data create record --sobject UnitOfMeasure --values "Name='Count' UnitCode='COUNT' UnitOfMeasureClassId={{UOM_CLASS_ID}} ConversionFactor=1 Sequence=1 Status='Active'" --target-org "$ORG" --json   # -> UOM_ID
# optional bigger unit: Name='Thousand' UnitCode='THOU' ConversionFactor=1000 Sequence=2
sf data update record --sobject UnitOfMeasureClass --record-id {{UOM_CLASS_ID}} --values "BaseUnitOfMeasureId={{UOM_ID}} DefaultUnitOfMeasureId={{UOM_ID}} Status='Active'" --target-org "$ORG" --json
```
Do not use a "Case"-type class for meters. Keep usage counts in a dedicated Usage class.

### Step 2: Usage-definition product (not sold)
This product defines the meter. Customers never buy it directly.
```bash
sf data create record --sobject Product2 --values "Name='{{RESOURCE_NAME}} Usage Definition' ProductCode='{{RESOURCE_CODE}}-DEF' StockKeepingUnit='{{RESOURCE_CODE}}-DEF' IsActive=true ConfigureDuringSale='NotAllowed' IsSoldOnlyWithOtherProds=true Description='Usage definition for {{RESOURCE_NAME}}. Not sold in the catalog.'" --target-org "$ORG" --json   # -> DEF_PRODUCT_ID
```
Do not add it to a catalog category, and do not give it a price book entry.

### Step 3: Usage resource (the meter)
```bash
sf data create record --sobject UsageResource --values "Name='{{RESOURCE_NAME}}' Code='{{RESOURCE_CODE}}' Category='Usage' Status='Draft' Description='{{RESOURCE_NAME}} count. Rated on monthly total.' UnitOfMeasureClassId={{UOM_CLASS_ID}} DefaultUnitOfMeasureId={{UOM_ID}} UsageDefinitionProductId={{DEF_PRODUCT_ID}}" --target-org "$ORG" --json   # -> USAGE_RESOURCE_ID
sf data update record --sobject UsageResource --record-id {{USAGE_RESOURCE_ID}} --values "Status='Active'" --target-org "$ORG" --json
```

### Step 4: Sellable plan product with the monthly minimum fee
`UsageModelType='Anchor'` makes the plan the anchor that carries the allowance and usage rates.
```bash
sf data create record --sobject Product2 --values "Name='{{PLAN_NAME}}' ProductCode='{{PLAN_SKU}}' StockKeepingUnit='{{PLAN_SKU}}' IsActive=true IsAssetizable=true ConfigureDuringSale='Allowed' UsageModelType='Anchor' Family='Usage Plans' Description='{{PLAN_NAME}} with a {{PLAN_MONTHLY_FEE}} monthly minimum. Per-unit usage is rated on top.'" --target-org "$ORG" --json   # -> PLAN_PRODUCT_ID
sf data create record --sobject ProductSellingModelOption --values "Product2Id={{PLAN_PRODUCT_ID}} ProductSellingModelId={{PSM_TERM_MONTHLY_ID}} IsDefault=true" --target-org "$ORG" --json
sf data create record --sobject PricebookEntry --values "Pricebook2Id={{PRICEBOOK_ID}} Product2Id={{PLAN_PRODUCT_ID}} ProductSellingModelId={{PSM_TERM_MONTHLY_ID}} UnitPrice={{PLAN_MONTHLY_FEE}} IsActive=true" --target-org "$ORG" --json
sf data create record --sobject ProductCategoryProduct --values "ProductCategoryId={{CATEGORY_ID}} ProductId={{PLAN_PRODUCT_ID}}" --target-org "$ORG" --json
```
Create the selling model option **before** the price book entry. The plan can also be a component of a bundle; in the source demo it sits inside a printer bundle.

### Step 5: Link the meter to the plan, and set its policies
```bash
sf data create record --sobject ProductUsageResource --values "ProductId={{PLAN_PRODUCT_ID}} UsageResourceId={{USAGE_RESOURCE_ID}} Status='Active' EffectiveStartDate=2026-01-01T00:00:00.000Z" --target-org "$ORG" --json   # -> PUR_ID
sf data create record --sobject ProductUsageResourcePolicy --values "ProductUsageResourceId={{PUR_ID}} ProductSellingModelId={{PSM_TERM_MONTHLY_ID}} RatingFrequencyPolicyId={{RATING_POLICY_ID}} UsageAggregationPolicyId={{AGGREGATION_POLICY_ID}} UsageOveragePolicyId={{OVERAGE_POLICY_ID}}" --target-org "$ORG" --json
```
If the default policies don't exist, create them first:
```bash
sf data create record --sobject RatingFrequencyPolicy --values "Name='Monthly Rating Frequency' RatingPeriod='Monthly'" --target-org "$ORG" --json
sf data create record --sobject UsageResourceBillingPolicy --values "Name='Monthly Total' Code='monthlytotal' UsageAccumulationMethod='Sum' UsageAccumulationPeriod='Monthly' Status='Active'" --target-org "$ORG" --json
sf data create record --sobject UsageOveragePolicy --values "Name='Default Usage Overage Policy' OverageChargeable='Yes'" --target-org "$ORG" --json
```
Set the EffectiveStartDate on or before the earliest quote start date you will test.

### Step 6: Included monthly allowance (grant), with renewal and rollover
```bash
sf data create record --sobject UsageGrantRenewalPolicy --values "Name='{{RESOURCE_NAME}} Refresh Policy' Code='{{RESOURCE_CODE}}-RENEW' Status='Active' IsRenewalAllowed=true RenewalFrequency=1 RenewalFrequencyUnit='Month'" --target-org "$ORG" --json   # -> RENEWAL_POLICY_ID
sf data create record --sobject UsageGrantRolloverPolicy --values "Name='{{RESOURCE_NAME}} Rollover Policy' Code='{{RESOURCE_CODE}}-ROLL' Status='Active' IsRolloverAllowed=true" --target-org "$ORG" --json   # -> ROLLOVER_POLICY_ID
sf data create record --sobject ProductUsageGrant --values "ProductUsageResourceId={{PUR_ID}} Type='Grant' Status='Draft' Quantity={{ALLOWANCE_QTY}} UnitOfMeasureId={{UOM_ID}} UnitOfMeasureClassId={{UOM_CLASS_ID}} UsageDefinitionProductId={{DEF_PRODUCT_ID}} ValidityPeriodTerm=1 ValidityPeriodUnit='Month' DrawdownOrder='GrantedFirst' RenewalPolicyId={{RENEWAL_POLICY_ID}} RolloverPolicyId={{ROLLOVER_POLICY_ID}} EffectiveStartDate=2026-01-01T00:00:00.000Z" --target-org "$ORG" --json   # -> GRANT_ID
sf data update record --sobject ProductUsageGrant --record-id {{GRANT_ID}} --values "Status='Active'" --target-org "$ORG" --json
```
`ProductId`, `UsageRsrcId` and `UsageModelType` on the grant are system-derived from the ProductUsageResource. Do not set them.

### Step 7: Usage rates (base rate + volume tiers)
Rates live on rate card entries for the **plan** product and the **usage resource**, on the same selling model.
```bash
# Base rate (what is charged when no tier applies)
sf data create record --sobject RateCardEntry --values "RateCardId={{BASE_RATE_CARD_ID}} ProductId={{PLAN_PRODUCT_ID}} UsageResourceId={{USAGE_RESOURCE_ID}} ProductSellingModelId={{PSM_TERM_MONTHLY_ID}} RateUnitOfMeasureId={{UOM_CURRENCY_ID}} Rate={{BASE_RATE}} RateNegotiation='Negotiable' Status='Active' EffectiveFrom=2026-01-01T00:00:00.000Z" --target-org "$ORG" --json
# Tier entry (no Rate; the tiers carry the values)
sf data create record --sobject RateCardEntry --values "RateCardId={{TIER_RATE_CARD_ID}} ProductId={{PLAN_PRODUCT_ID}} UsageResourceId={{USAGE_RESOURCE_ID}} ProductSellingModelId={{PSM_TERM_MONTHLY_ID}} RateUnitOfMeasureId={{UOM_CURRENCY_ID}} RateNegotiation='Negotiable' Status='Active' EffectiveFrom=2026-01-01T00:00:00.000Z" --target-org "$ORG" --json   # -> TIER_RCE_ID
# One RateAdjustmentByTier per band (AdjustmentType Override = the per-unit rate for that band)
sf data create record --sobject RateAdjustmentByTier --values "RateCardEntryId={{TIER_RCE_ID}} AdjustmentType='Override' LowerBound=1 UpperBound=2000 AdjustmentValue=0.008" --target-org "$ORG" --json
sf data create record --sobject RateAdjustmentByTier --values "RateCardEntryId={{TIER_RCE_ID}} AdjustmentType='Override' LowerBound=2001 UpperBound=5000 AdjustmentValue=0.010" --target-org "$ORG" --json
sf data create record --sobject RateAdjustmentByTier --values "RateCardEntryId={{TIER_RCE_ID}} AdjustmentType='Override' LowerBound=5001 UpperBound=10000 AdjustmentValue=0.012" --target-org "$ORG" --json
```
- Bands must be contiguous and non-overlapping. Leave UpperBound blank on the last band if usage is unlimited.
- `RateCardType`, `UsageProductId`, and the default unit / unit class fields on RateCardEntry are derived. Do not set them.
- If the price book has no rate cards, create `RateCard` (Type `Base` and `Tier`, EffectiveFrom in the past) and link each with `PriceBookRateCard` (PriceBookId, RateCardId).

### Step 8: Sync pricing data
New rate card entries, tiers and price book entries are not used by pricing until the pricing lookup tables are refreshed. Run **Sync Pricing Data** (Salesforce Pricing Setup), or call it directly:
```bash
sf api request rest "/services/data/v$API_VERSION/connect/core-pricing/sync/syncData" --method GET --target-org "$ORG"
```
Wait about a minute, then confirm the refresh:
```bash
sf data query --target-org "$ORG" -q "SELECT DeveloperName, LastSyncDate FROM DecisionTable WHERE DeveloperName LIKE 'Rate_Card_Entr%' OR DeveloperName LIKE 'Rate_Adjustment_by_Tier%' OR DeveloperName LIKE 'Price_Book_Entry%'"
```
All LastSyncDate values should be after your changes.

## Verify
1. **Chain is complete:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Product.StockKeepingUnit, UsageResource.Code, Status FROM ProductUsageResource WHERE ProductId='{{PLAN_PRODUCT_ID}}'"
   sf data query --target-org "$ORG" -q "SELECT Quantity, ValidityPeriodUnit, Status, RenewalPolicy.Name, RolloverPolicy.Name FROM ProductUsageGrant WHERE ProductUsageResourceId='{{PUR_ID}}'"
   sf data query --target-org "$ORG" -q "SELECT RateCard.Type, Rate, Status, (SELECT LowerBound, UpperBound, AdjustmentValue FROM RateAdjustmentByTiers) FROM RateCardEntry WHERE ProductId='{{PLAN_PRODUCT_ID}}' AND UsageResourceId='{{USAGE_RESOURCE_ID}}'"
   ```
   If the tier subquery relationship name is rejected, query RateAdjustmentByTier by RateCardEntryId instead.
2. **Quote test:**
   1. Create a Draft quote on a test opportunity with the Standard price book.
   2. Add the plan (Browse Catalogs or Place Sales Transaction), qty 1, Term Monthly, 12 months.
   3. Check that the line price is the monthly fee × term.
   4. Check that the usage rates are attached: `SELECT COUNT() FROM QuoteLineRateCardEntry WHERE QuoteLineItem.Product2Id='{{PLAN_PRODUCT_ID}}'` returns > 0 (one per base/tier entry).
   5. In the quote line editor, the usage/rates panel shows the base rate and tiers.
3. **Asset test (optional):** order and activate the quote. `SELECT COUNT() FROM AssetRateCardEntry WHERE Asset.Product2Id='{{PLAN_PRODUCT_ID}}'` returns > 0, and the asset shows the allowance.
4. Delete the test quote/opportunity afterwards if the user wants a clean org.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Delete only records this run created (keep the Ids from the Build steps); never delete reused rate cards, policies, selling models or units. Anything referenced by a quote, order or asset (including the test ones from Verify) cannot be deleted: delete those test records first, or leave the plan and set it inactive instead.
Reverse order, each as `sf data delete record --sobject <Object> --record-id <Id> -o "$ORG" --json`:
1. `RateAdjustmentByTier` (3 bands), then the two `RateCardEntry` rows (Step 7).
2. `ProductUsageGrant` (set Status back to Draft first if the delete is rejected), then `UsageGrantRolloverPolicy` and `UsageGrantRenewalPolicy` (Step 6).
3. `ProductUsageResourcePolicy`, then `ProductUsageResource`; delete any policies created in Step 5 only if you created them (Step 5).
4. `ProductCategoryProduct`, `PricebookEntry`, `ProductSellingModelOption`, then the plan `Product2` (Step 4; if it cannot be deleted, set `IsActive=false`).
5. `UsageResource` (set Status Draft or Inactive first if needed), then the usage-definition `Product2` (Steps 3 and 2).
6. Only if created in Step 1: clear `BaseUnitOfMeasureId`/`DefaultUnitOfMeasureId` on the `UnitOfMeasureClass`, delete the `UnitOfMeasure`, then the class.
7. Re-run Step 8 (Sync Pricing Data) so the lookup tables drop the removed entries, and re-run the Verify queries: they should return no rows.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
