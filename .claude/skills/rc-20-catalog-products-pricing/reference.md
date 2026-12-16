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
**Fix:** Use the Setup UI rebuild (Step 7). `GET /connect/pcm/index/snapshots` is useful to see the last build time.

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
