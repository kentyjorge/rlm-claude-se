# rc-35-quote-group-workspace: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Default catalog not found, so the catalog picker always shows
**Cause:** no default catalog in Product Discovery Settings, the remote site setting is missing or has the wrong URL, or the session id couldn't be read.
**Fix:** Set the default catalog, point `RLM_OrgDomain` at `<<MY_DOMAIN_URL>>`, and make sure `RLM_SessionId` is accessible via the permission set. The method returns null on failure by design, so the picker is the fallback, not an error.

### Issue: `Page.RLM_SessionId` does not exist at compile time
**Cause:** the Visualforce page wasn't deployed before the Apex.
**Fix:** Deploy `pages/` first (Step 3).

### Issue: Duplicate link errors when saving group records
**Cause:** `Link_Key__c` is unique, which is intentional.
**Fix:** The controller rejects repeats with "Each linked record can be linked to a group only once." Deduplicate the selection in the UI.

### Issue: Lines added through Add Products land in no group
**Cause:** `assignNewLines` didn't run, usually because the flow's FINISHED status wasn't handled.
**Fix:** Keep the `handleCatalogStatus` → `finishCatalog` wiring and pass the line ids captured *before* opening the catalog.

### Issue: "Transaction Incomplete" on the quote
**Cause:** something wrote lines with direct DML.
**Fix:** Route writes through `placeWithPricing` / PST, or call `RLM_PlaceSalesTransaction.revalidate(quoteId)` after unavoidable DML.

### Issue: Grand Total stale in the record header
**Fix:** `notifyRecordUpdateAvailable([{recordId}])` plus `RefreshEvent` after each write. Already in `applyWorkspace`.

### Issue: Multi-currency deploy error on `CurrencyIsoCode`
**Cause:** the line query selects it and the org is single-currency.
**Fix:** Remove `CurrencyIsoCode` from the query and the `LineRow`, and drop `currency-code` from the component.

## Notes
- Everything is WITH USER_MODE and `as user`, so sharing and FLS are respected. The permission set is the access gate.
- Group names are deduplicated and blanks are skipped on create.
- Orphaned links, where the group is gone or the record changed account, are filtered out on load and cleaned up on save.
- Component rows never show the row menu. Remove a single component through Configure on its parent.
- Recipe order: `.claude/skills/rc-11-pst-commit-layer` → `.claude/skills/rc-32-custom-product-list` → `.claude/skills/rc-33-reconfigure-bundle-line` → `.claude/skills/rc-34-line-editor-row-actions` → this one.
