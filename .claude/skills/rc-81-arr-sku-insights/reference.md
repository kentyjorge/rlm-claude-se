# rc-81-arr-sku-insights: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Trend is flat or the bridge is all zero
**Cause:** no asset history older than this month.
**Fix:** Run Step 6, or widen the window to 18–24 months.

### Issue: A downsell doesn't show as contraction
**Cause:** platform quirk: a negative-quantity amendment keeps the **old MRR** on the new AssetStatePeriod and records `MrrChange = 0`.
**Fix:** Already handled. The controller re-prices such periods at the previous unit MRR (`correctDownsells`), and derives the action's MRR change from quantity × unit MRR. Explain this if someone compares against raw records.

### Issue: Dashboard deploy fails with "Unable to find id of parent folder"
**Cause:** the dashboard folder file was named `<Folder>-meta.xml`, so it deployed as a report folder.
**Fix:** Name it `<Folder>.dashboardFolder-meta.xml` (the generator does this).

### Issue: Report deploy fails on column names, or a report shows only the current period
**Cause:** custom report type columns use `Asset$Name`, `Asset$Product2.ProductCode`, `Asset.AssetActions$CategoryEnum` and so on, and need a `timeFrameFilter` with `INTERVAL_CUSTOM`. API names like `Asset.Name` are rejected.
**Fix:** Use the generator.
**Tip:** If unsure about a name, create a throwaway report with `POST /analytics/reports`, retrieve it, read its XML, then delete it.

### Issue: Dashboard deploy fails on `runningUser`
**Fix:** Set `RUNNING_USER` to an active username in the target org and regenerate.

### Issue: Seeding fails with "Could not find product with ID"
**Cause:** the account currency has no price book entries (multi-currency orgs).
**Fix:** Use USD accounts, or add prices in that currency.

### Issue: Seeded assets renew for 12 years
**Cause:** renewal term set as 12 Months on Term Annual assets.
**Fix:** The script sets 1 / Annual. Keep the selling model's unit.

### Issue: `initiateAmendment` fails with "expected String[]" or "doesn't belong to contract"
**Fix:** `amendAssetIds` must be an array of top-level assets (bundle parent or standalone), and don't pass `amendContractId`: the seed script's assets aren't linked to its contract. The script already does both. `amendContractId` is optional. Pass it only when every asset in `amendAssetIds` is linked to that contract (`AssetContractRelationship`, created when the contract comes from the quote, as in RC-60); otherwise the call fails with "Asset <id> doesn't belong to <contract id>". Without it, the amendment runs on the assets alone (verified Dec 18, 2026).

### Issue: The tab is empty for a user
**Fix:** Assign `RI_Revenue_Insights`. The user also needs read access to Asset, AssetStatePeriod, AssetAction, Opportunity and Quote.

## Notes
- **Rollback:**
  1. Remove the tab from the app.
  2. Delete the dashboard, reports, folders, FlexiPage, tab, permission set, LWC, Apex classes, report type and Motion field (destructive deploy, in reverse order).
  3. Seeded data: close or delete the opportunities in `seed_state.json`. Orders, contracts and assets are activated records, so prefer seeding in a disposable demo org.
- **Data definitions:**
  - ARR = point-in-time MRR × 12 from AssetStatePeriod.
  - Pipeline = open opportunity Amount. By product uses the latest priced quote's lines, else the opportunity products; the remainder of the Amount is "No products yet".
- Related recipes:
  - RC-61 Lifecycle · Renewals, Amendment Upsell & Date Sync (renewal-term rules)
  - RC-20 Catalog (products and the Term Annual prices the seeding needs)
  - RC-01 Data (demo accounts)

## Field notes (the source demo org, Dec 15, 2026)
- With the superseded folder file left out, the full dry run and the deploy succeeded in one pass. **3/3** tests pass, `RI_RevenueInsightsController` 96%. The permission set was assigned to the admin; no history seeding was done.
- **Adding the tab to `RLM_Revenue_Cloud` touches a shared app:** retrieve it fresh, back it up, tell other agents, and insert only `<tabs>RI_Revenue_Insights</tabs>` after `standard-Asset` (10 → 11 tabs there).
- Report rows: SKU Pipeline 123, SKUs by Account 11 (a matrix: the values sit under the group keys, not in detail rows), Expansion by SKU 5, Bundle Entitlements 31, What They Bought 11.
- **Two ARR numbers:** this tab shows **current** ARR (point-in-time MRR × 12, about $238K there). RC-80's Revenue Insights shows ARR **movement** ($588K). They differ by design; say so in the demo.
