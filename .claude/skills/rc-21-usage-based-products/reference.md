# rc-21-usage-based-products: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Quote line has no usage rates (QuoteLineRateCardEntry count 0)
**Cause:** one of the following:
- Pricing data not synced after creating rates.
- Rate card entry on a different selling model or product than the quote line.
- EffectiveFrom / EffectiveStartDate after the quote start date.
- Rate cards not linked to the quote's price book.

**Fix:** Step 8, then check that ProductSellingModelId, EffectiveFrom and PriceBookRateCard match. Re-add the line to the quote.

### Issue: Adding a product fails with "Required fields are missing: [PricebookEntryId]" or "Could not find product with ID"
**Cause:** new products or price book entries exist, but the pricing/config lookup tables weren't refreshed yet. This was seen in the source demo for brand-new products and bundle components.
**Fix:** Step 8 (Sync Pricing Data), wait a minute, retry.

### Issue: Price book entry insert fails with a selling model error
**Cause:** the PricebookEntry was created before the ProductSellingModelOption.
**Fix:** create the ProductSellingModelOption first (Step 4 order).

### Issue: Insert rejects ProductId / UsageRsrcId / RateCardType / UsageProductId
**Cause:** these fields are system-derived (not createable).
**Fix:** leave them out. They fill in from the parent ProductUsageResource / RateCard.

### Issue: Plan line priced for 1 month only when it sits inside a bundle
**Cause:** bundle children added automatically are created at qty 1 with a 1-month pricing term.
**Fix:** after adding the bundle, update each child line's Quantity, StartDate and EndDate to match the parent. Avoid parent quantity > 1 if the child is not quantity-editable; otherwise the bundle validation fails with "Cannot have a fractional quantity".

## Verified upstream (Release 264)
- **The refresh returns before the tables are fresh.** After a decision-table refresh (or Sync Pricing Data), upstream saw tiered, bundle-adjustment and cost tables stay stale for about 3 minutes. A quote priced about 30 seconds after the refresh "finished" got empty volume and cost lookups, with no error raised. **Don't price until the tables your pricing reads are done.**
- **Wait rule.** Note the time T0 just before you start the refresh. Then poll until **every** table your pricing reads meets both conditions:
  - the later of `LastSyncDate` and `LastIncrementalSyncDate` is after T0;
  - `RefreshStatus = 'Completed'`, with the same stamp on two polls about 30 seconds apart.

  Stop and report:
  - if a table is missing or inactive;
  - if `Failed` or `CompletedWithWarnings` appears once the stamp is after T0;
  - if a table hasn't met both conditions about 10 minutes after the last refresh request. Normal is 3–4 minutes.
  ```bash
  sf data query -o "$ORG" -q "SELECT DeveloperName, Status, RefreshStatus, RefreshFailureReason, LastSyncDate, LastIncrementalSyncDate FROM DecisionTable WHERE DeveloperName IN ('<table1>','<table2>')"
  ```
- A "stale" check alone isn't enough. It can pass mid-refresh, because a deleted source row or a "not comparable" table never reads as stale.
- **Rating, qualification and tax tables have no runtime refresh.** After editing their setup data, refresh them explicitly (Decision Table Manager → refresh stale only) and wait the same way.
- Usage products also depend on **rating** tables, which have no runtime refresh. Refresh them explicitly after editing rates or tiers, and wait before rating a usage summary.
- Source: Revenue Cloud Base Foundations (Apache 2.0), decision tables, reviewed 05fd64ac.

## Notes
- Pricing model in plain terms: the customer always pays the plan fee (the minimum). The allowance is consumed first (DrawdownOrder GrantedFirst), and usage above it is rated per unit at the tier for the monthly total. Unused allowance rolls over, and the allowance refreshes monthly.
- To offer selectable volume tiers (e.g. Standard / Value / Premium plans with different minimums and rates), create one plan product per tier, or use attribute-based rate cards (`RateCard.Type = 'Attribute'`). Each plan repeats Steps 4–7 against the same usage resource.
- Keep the usage-definition product out of catalogs and price books. It exists only to define the meter.
- Source: a customer Revenue Cloud demo (Oct–Nov 2026). The base rate card entry, tier entry with 3 bands, and 4,000-copy allowance were verified working: usage rates were attached to 32 quote lines and 16 assets.
