# Usage Product Setup Guide

How to set up a metered Revenue Cloud product in Claude Code. The steps apply to any sellable product and any usage resource. QuantumBit Database products are the worked examples. Values below were read from a demo org on 2026-12-01.

This is design-time setup: the product, the meters, the grants, and the rates. Recording usage and rating a closed period is a later step. The upstream rlm-base-dev repo has a usage-consumption skill for that step.

Deeper notes: see [rc-k16-usage-products-setup](../rc-k16-usage-products-setup/) and [rc-k20-usage-rating](../rc-k20-usage-rating/) and [rc-k15-product-creation-order](../rc-k15-product-creation-order/).

Org commands use `sf` and `--target-org "$ORG"`. Swap the alias when the target org is different. Place components on pages yourself. Do not deploy Lightning record pages or page layouts.

## What you are building

A usage product is a normal `Product2` with a selling model and a price book entry, plus the records below. Create parents before children. Set `Product2.UsageModelType` before any usage record points at the product.

| Object | Role |
|---|---|
| `UnitOfMeasureClass`, `UnitOfMeasure` | What the meter counts (minutes, TB, tokens) and what a rate is denominated in (USD, TOKEN-UOM) |
| `UsageResourceBillingPolicy` | How usage accumulates (daily or monthly, total or peak). There is no object named `UsageAggregationPolicy`; the policy record is this one |
| `UsageResource` | The meter. `Code` is unique. `Category` is Usage, Token, or Currency |
| Usage-definition product | A `Product2` that is not sold. Named on the meter and on each grant |
| `ProductUsageResource` (PUR) | Binds one sellable product to one meter |
| `ProductUsageResourcePolicy` (PURP) | Rating frequency, accumulation, commitment, and overage for that binding |
| `ProductUsageGrant` (PUG) | Included allowance, or the committed amount, for that binding |
| `RateCard`, `RateCardEntry`, `RateAdjustmentByTier` | What one unit of usage costs |

Policies a PURP or grant points at: `RatingFrequencyPolicy`, `UsageOveragePolicy`, `UsageCommitmentPolicy`, `UsageGrantRenewalPolicy`, `UsageGrantRolloverPolicy`.

## Pick the usage model type

`UsageModelType` decides which policy fields the platform accepts.

| Type | What it does | Policy on the PURP | Grant | QuantumBit Database example |
|---|---|---|---|---|
| `Anchor` | The product usage is recorded against | Rating frequency is required. Overage policy is allowed only here | Optional included quantity | `QB-DB` QuantumBit Database |
| `Anchor` (token) | Same, plus a Token-category meter | Token PUR is activated before the usage PURs | Included tokens | `QB-DB-TOKEN` QuantumBit Database (Token Based) |
| `Pack` | Tops up an anchor's allowance | None. A policy on a pack is rejected | The top-up quantity | `QB-DAT-THPT` Additional Data Throughput; `QB-TOKENS-PACK` QuantumBit Tokens Pack |
| `Commit` | Discounts the anchor's token rate | Commitment policy only | Committed token quantity | `QB-CMT-TKN-FLAT`, `QB-CMT-TKN-TIER`, `QB-CMT-TKN-EACH` |
| `CommitmentQuantity` | Quantity commitment on a usage meter | Commitment policy only | Committed quantity | `QB-QTY-CMT` QuantumBit Database (Quantity Commit) |
| `CommitmentSpend` | Monetary commitment on a Currency meter | Commitment policy only | Committed amount | `QB-MTY-CMT` QuantumBit Database (Monetary Commit) |

A pack adds allowance. A commitment discounts a rate and brings its own committed amount. A commitment only matches a meter the anchor also consumes.

## Order of operations

Use this order for any product. The QuantumBit names in parentheses are one instance of each step, from `QB-DB` unless noted.

1. **Units.** Create the `UnitOfMeasureClass`, then each `UnitOfMeasure`. Add one `CURRENCY`-class unit for every currency you will rate in. (`TIME` / Minutes for compute; `DATAVOL` / Terabyte for storage; `CURRENCY` / USD for money.)
2. **Accumulation policy.** Create a `UsageResourceBillingPolicy` whose period is shorter than the rating period. Daily accumulation with monthly rating is the working combination. Monthly accumulation with monthly rating fails later, when empty usage summaries are created.
3. **Usage-definition product.** Create the unsold `Product2` the meter and grants will name. (`QB-CPU-BLNG` for compute, `QB-DATA-STORAGE-BLNG` for storage.)
4. **Meter.** Create the `UsageResource`: unique `Code`, `Category` (Usage, Token, or Currency), unit class, default unit, and the definition product. Load a Token resource before any usage resource that points at it. (`UR-CPUTIME` Compute Time; `UR-DATASTORAGE` Data Storage. Both are `Category = Usage` and Active.)
5. **Sellable product.** Create the `Product2` with `UsageModelType` set on insert, then its selling-model option, catalog category, and price book entry. Follow [product creation order](../rc-k15-product-creation-order/) for those catalog steps. (`QB-DB`, `UsageModelType = Anchor`. Standard price book, USD, selling model **Term Annual** / `TermDefined`, unit price 12000.)
6. **Policies.** Create the renewal, rollover, overage, commitment, and rating-frequency policies you will point at. `RatingFrequencyPolicy.Name` is required. On this org the grants use renewal policy `DEFAULT_MONTHLY_REFRESH_POLICY` and rollover policy `UGRP-NOEXP`.
7. **Binding.** Create one `ProductUsageResource` per product and meter. (`QB-DB` → `UR-CPUTIME` and `QB-DB` → `UR-DATASTORAGE`, both Active.)
8. **Binding policy.** Create the `ProductUsageResourcePolicy`. Shape depends on `UsageModelType` (see the table above). An anchor needs `RatingFrequencyPolicyId`. On 264 the accumulation policy is set here; `UsageResource` no longer has its own billing-policy field.
9. **Grant.** Create the `ProductUsageGrant` when the product includes an allowance or a commitment. Point it at the same binding, the definition product, the unit, and the renewal and rollover policies.
10. **Rates.** Create the `RateCard` and its `PriceBookRateCard` link. Create each `RateCardEntry` in **Draft**, with the product, the meter, the consumption unit, the rate unit, and the same `ProductSellingModel` as that product's Standard price book entry. Add `RateAdjustmentByTier` rows while the parent entry is still Draft. Then activate the entry.
11. **Activate, in order.** Unit class and meter, then token PURs, then other PURs, then grants, then rate card entries. A `CommitmentSpend` product needs its Currency PUR active before its Usage PURs.
12. **Refresh rating decision tables.** Active rate rows stay invisible to rating until the rating decision tables are refreshed. In the foundations repo that is `cci task run refresh_dt_rating` and `cci task run refresh_dt_rating_discovery` (set the CCI default org first; some of these tasks ignore `--org`).

`EffectiveFrom` on the rate card and on each entry must be on or before the day you will quote.

## Rates

Currency is the rate's `RateUnitOfMeasure` (a `CURRENCY`-class unit). Rate objects have no `CurrencyIsoCode` that selects the quote currency. A GBP quote rates when a GBP-denominated entry exists for that product and meter.

- **Base card** (`RateCard.Type = Base`): put `Rate`, `RateUnitOfMeasure`, and `RateNegotiation` on the `RateCardEntry`.
- **Tier card** (`RateCard.Type = Tier`): leave `Rate` empty. Bands live on `RateAdjustmentByTier` (`AdjustmentType` Override or Percentage, `LowerBound`, `UpperBound`, `AdjustmentValue`). Bounds are consumption quantities in the entry's consumption unit.
- **Selling model:** `RateCardEntry.ProductSellingModelId` matches the Standard `PricebookEntry` for that SKU. On `QB-DB` both are **Term Annual**.
- **Meter:** `UsageResourceId` on the entry is required. Rating selects entries by resource.

`RateAdjustmentByTier` is the usage-rate tier. `PriceAdjustmentTier` belongs to a price adjustment schedule and does not price usage.

Tier bands are inserted while the parent `RateCardEntry` is Draft. A Draft entry is invisible to rating, so activate it after the bands exist.

## Worked example: an anchor with two meters

`QB-DB` (QuantumBit Database) is an anchor. Usage is recorded against this product. It is bound to two meters.

| Meter | Code | Counts in | Definition product | Included grant (live) | Base USD rate (live) |
|---|---|---|---|---|---|
| Compute Time | `UR-CPUTIME` | Minutes (`m`, class `TIME`) | `QB-CPU-BLNG` | 0 minutes, type Grant, 1 Month, Active | 0.004 per minute |
| Data Storage | `UR-DATASTORAGE` | Terabytes (`TB`, class `DATAVOL`) | `QB-DATA-STORAGE-BLNG` | 5 TB, type Grant, 1 Month, Active | 10 per TB |

Both grants renew on `DEFAULT_MONTHLY_REFRESH_POLICY` and roll on `UGRP-NOEXP`. Both base entries are on **Base Rate Card**, status Active, selling model Term Annual, rate unit USD.

The same product also has a **Tier Rate Card**. Those entries have an empty `Rate`. USD compute tiers on `UR-CPUTIME` (Override, bounds in minutes):

| Lower | Upper | Rate (USD / minute) |
|---|---|---|
| 1 | 100 | 0.004 |
| 100 | 200 | 0.0045 |
| 200 | 300 | 0.005 |
| 300 | 999999999 | 0.006 |

Copy this shape for any new anchor: one PUR per meter, one grant per included allowance, one base entry per meter and currency, and tier bands only on the tier card.

**This org is missing the anchor policy.** `QB-DB` has zero `ProductUsageResourcePolicy` rows. A new anchor still needs one per binding. The foundations plan for this SKU uses monthly rating, daily accumulation (`dailytotal` on compute, `dailypeak` on storage), and **Default Usage Overage Policy**. The live grants also differ from that plan (the plan's storage grant is 10 TB; the org's is 5 TB). Treat the org as a structural example. Confirm quantities in the org you are editing before you copy a number.

## Other patterns on the same products

### Token anchor

`QB-DB-TOKEN` (QuantumBit Database, Token Based) is an anchor with three bindings, all Active:

- Token meter `QB-TOKEN` (Quantum Tokens, category Token, unit `TOKEN-UOM`, definition product `QB-TOKEN-DEF`). Grant: 100000 tokens, type Grant. Base USD rate: 0.50 per token, Term Annual.
- Usage meters `UR-CPUTIME-TKN` and `UR-DATASTORAGE-TKN`. Each PUR's `TokenResource` is `QB-TOKEN`.

Activate the token PUR before the usage PURs. Usage rates for a token anchor are often denominated in the token unit; the token meter itself is rated in money, as the 0.50 USD entry shows.

### Pack

`QB-DAT-THPT` (Additional Data Throughput) is `UsageModelType = Pack` and is bound to `UR-DATAXFR` (Data Throughput, Gigabytes). `QB-TOKENS-PACK` is a pack bound to `QB-TOKEN`.

For any pack: create the PUR and the grant for the top-up quantity. Leave the PURP off the pack. Put rating frequency and accumulation on the anchor that consumes that same meter. This org currently has no grant on either pack SKU; the foundations plan grants 100 GB on `QB-DAT-THPT` and 5000 tokens on `QB-TOKENS-PACK`.

### Commitment

Commitments in this org, each with a PURP that carries only **Lowest Commitment Rate** (no rating frequency, no accumulation, no overage):

| SKU | Type | Meter | Grant (live) |
|---|---|---|---|
| `QB-QTY-CMT` | `CommitmentQuantity` | `UR-CPUTIME` and `UR-DATASTORAGE` | 1000 minutes and 1000 TB, type Commit |
| `QB-MTY-CMT` | `CommitmentSpend` | `UR-USD` (Currency), plus `UR-CPUTIME-MTY` and `UR-DATASTORAGE-MTY` | 5000 USD on `UR-USD`, type Commit |
| `QB-CMT-TKN-FLAT` | `Commit` | `QB-TOKEN`, plus `UR-CPUTIME-TKN` and `UR-DATASTORAGE-TKN` | 1000 tokens on `QB-TOKEN`, type Commit |

`QB-CMT-TKN-TIER` and `QB-CMT-TKN-EACH` follow the same token-commit shape. The discount itself is a tier rate adjustment on the anchor's usage meters. The commitment product does not replace the anchor's rate card.

Selling a commitment is three steps: sell the anchor, sell the commitment, then link them with `UsageCmtAssetRelatedObj` (`AssetId` is the commitment asset, `RelatedObjectId` is the anchor). `UsageCommitmentPolicy.CommitmentRate` chooses overage behavior. **Lowest Commitment Rate** keeps the discounted rate after the commitment is used up. **Bounded Object Rate** returns to the anchor rate. That choice is the policy record; a later sale does not snapshot it.

## Verify

Run these against the org. Replace the SKU.

```bash
sf data query --target-org "$ORG" --query \
  "SELECT StockKeepingUnit, UsageModelType FROM Product2 WHERE StockKeepingUnit = 'QB-DB'"

sf data query --target-org "$ORG" --query \
  "SELECT UsageResource.Code, UsageResource.Category, Status FROM ProductUsageResource WHERE Product.StockKeepingUnit = 'QB-DB'"

sf data query --target-org "$ORG" --query \
  "SELECT ProductUsageResource.UsageResource.Code, RatingFrequencyPolicy.RatingPeriod, UsageAggregationPolicy.Code, UsageCommitmentPolicy.Name, UsageOveragePolicy.Name FROM ProductUsageResourcePolicy WHERE ProductUsageResource.Product.StockKeepingUnit = 'QB-DB'"

sf data query --target-org "$ORG" --query \
  "SELECT ProductUsageResource.UsageResource.Code, Type, Quantity, UnitOfMeasure.UnitCode, Status FROM ProductUsageGrant WHERE ProductUsageResource.Product.StockKeepingUnit = 'QB-DB'"

sf data query --target-org "$ORG" --query \
  "SELECT UsageResource.Code, RateCard.Name, RateCard.Type, Rate, Status, ProductSellingModel.Name, RateUnitOfMeasure.UnitCode FROM RateCardEntry WHERE Product.StockKeepingUnit = 'QB-DB' AND RateUnitOfMeasure.UnitCode = 'USD'"
```

An anchor setup is complete when each meter has an Active PUR, an Active grant if you intended an allowance, a PURP with a rating frequency, and an Active rate entry whose selling model matches the Standard price book entry. A Draft rate entry will not rate. Rates loaded or edited after the last decision-table refresh will not rate either.

In the foundations repo, `python scripts/qb_usage.py audit --org <alias>` checks the QuantumBit design. That audit is specific to the QuantumBit plans.

## Failures that produce no useful error

- **Pack policy.** Saving a `ProductUsageResourcePolicy` on a Pack product fails: the pack usage model type cannot be saved. Put the policy on the anchor.
- **Commitment policy shape.** On `Commit`, `CommitmentQuantity`, and `CommitmentSpend`, `RatingFrequencyPolicyId` and `UsageAggregationPolicyId` must be empty. The platform error names the field. The only accepted shape is the commitment policy alone.
- **Overage on a non-anchor.** `UsageOveragePolicyId` is accepted on an anchor PURP.
- **Period order.** Billing period, rating period, and accumulation period must be in descending length. Monthly rating with monthly accumulation fails the Create Empty Summaries batch and blocks the pipeline.
- **Rating frequency name.** `RatingFrequencyPolicy.Name` is required. An anchor PURP then fails with a "complete this field" error if the policy is missing.
- **Token activation.** Activating a usage PUR whose meter has a token association can fail because the platform fills `TokenResourceId` and then refuses to edit it on an Active PUR. Activate the token PUR first. The foundations script `scripts/apex/activateRatingRecords.apex` clears `TokenResourceId` in the same update that sets `Status = Active`.
- **One tier band on a token meter.** A `Category = Token` resource accepts a single `RateAdjustmentByTier` row.
- **Decision tables.** Creating Active rate entries does not refresh them. Rating keeps the previous rates until `refresh_dt_rating` and `refresh_dt_rating_discovery` have run.
- **Live org reload.** The QuantumBit rating and rates plans delete and reinsert design-time rows. That cannot run cleanly in an org that already has usage assets. Add a new product by creating its own rows. Reloading rates into an org with assets leaves Draft duplicates beside the Active entries.

## After setup

Build the asset, record usage against the anchor into a past period, then orchestrate. A commitment is a rate modifier; usage is recorded on the anchor. One closed period does not reopen. Details: the upstream usage-consumption skill.
