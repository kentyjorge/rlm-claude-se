# rc-20-catalog-products-pricing: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: `REQUIRED_FIELD_MISSING: [Code]` on insert
**Cause:** `ProductClassification` (and `AttributePicklist`, `AttributePicklistValue`) require `Code`.
**Fix:** Set a unique Code on each record (the scripts do this from the spec).

### Issue: Compile error "Field is not writeable: Product2.ProductClass"
**Cause:** ProductClass is system-derived (Simple, Bundle, etc.).
**Fix:** Don't set it. Leave `ProductPurpose='Sell'` and `BasedOnId`.

### Issue: Catalog browse returns `"result": []` although the categories show product counts
**Cause:** The product discovery index predates the new products, even for products placed in existing categories.
**Fix:** Run Step 7 (full rebuild), then poll. Clearing the catalog's EffectiveStartDate alone does not help.

### Issue: Products appear in browse but `prices` is empty
**Cause:** The pricing data wasn't synced after the price book entries were created, and/or no selling-model option was marked default.
**Fix:** Run Step 4 and Step 8. Prices appear about a minute after the sync.

### Issue: Quote line has no "Configure" action
**Cause:** `Product2.ConfigureDuringSale` is null.
**Fix:** Run Step 5. The action appears on the next page load, with no reindex needed.

### Issue: Level price applied, but the configurator shows the default value
**Cause:** Attribute values posted or patched through the sales transaction API are used for that pricing run but not persisted. The saved value stays the default, and the next reprice reverts the price.
**Fix:** Change levels only through the configurator UI (or the configurator APIs). Delete any test quotes created with posted attributes.

### Issue: Markups show as a negative percentage, and the quote summary shows a negative "Discount"
**Cause:** Expected. Markups are modeled as negative discounts.
**Fix:** None needed. Brief demo presenters to call these "level uplifts".

### Issue: Index-deploy API errors (`/connect/pcm/index/deploy` keeps rejecting fields; `/snapshots` is GET-only)
**Fix:** Check the request against RC-K11 (`buildType` FULL or INCREMENTAL, `activationType` IMMEDIATE, API 63.0+). If it still fails, use the Setup UI rebuild (Step 7). `GET /connect/pcm/index/snapshots` shows the last build time.

### Issue: `$ORG` is empty or points at the wrong org
**Cause:** Shell state does not persist between Bash calls, so `ORG` must come from settings.
**Fix:** Set it in `.claude/settings.local.json` (`{"env":{"ORG":"<alias>"}}`, restart the session) or prefix the command with `ORG=<alias>`; run `scripts/check-org.sh`.

### Issue: `QuoteLineItemAttribute` query errors with "not yet supported by this sObject storage type"
**Fix:** Filter with `QuoteLineItemId IN (SELECT Id FROM QuoteLineItem WHERE QuoteId='...')`, or use the child subquery from QuoteLineItem shown in Verification.

## Notes
- Keep every record behind the two prefixes (`{{PREFIX}}-` product codes, `{{CODE_PREFIX}}_` record codes, `ABA_{{PREFIX}}_` rule names). Rollback = deactivate products by prefix, delete adjustment rules by name prefix.
- Don't modify existing catalogs, classifications or price adjustment schedules; only add rules to the active Attribute schedule.
- Booking-type style attributes (informational, not price impacting) belong on every product's classification from the start, so reporting needs are met later.
- Price book entries use the Standard Price Book with `ProductSellingModelId`; one entry per product per selling model.
- Run order matters: 1 → 2 → 3 → 4 → 5 → 6, then 7 and 8. Re-run 7 (partial) and 8 after any later change.
- Related: the "Bundles & Configuration Rules" recipe (separate) covers bundles, component groups, constraint models, derived pricing and volume tiers.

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
- Tables to wait on after loading level or attribute prices: every price-adjustment and volume or tier table your pricing procedure reads. List them from the procedure's lookup steps.
- Source: Revenue Cloud Base Foundations (Apache 2.0), decision tables, reviewed 05fd64ac.

- **After changing a bundle's CML, cycle the constraint-model version.** Importing CML into an **active** version doesn't redeploy it. Deactivate, then reactivate, the version through the constraint-version resource or the Constraint Builder buttons, one model at a time, and check `success` in each response body (HTTP 200 alone doesn't mean it worked). **Never** flip `ExpressionSetVersion.IsActive` with a data update to do this: it skips compilation, and the solver can keep running the old model. Verify by configuring the bundle on a test quote and confirming the new rule fires.
- Moving a model between orgs: the Metadata API carries the `ExpressionSetDefinition` shell without the CML body or the `ExpressionSetConstraintObj` rows. Load the product data first (products match by Name, components by composite key, including Sequence), then import the CML and rows, then cycle the version.
