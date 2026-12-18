# rc-31-ramp-lines-builder: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "We couldn't access the credential(s)" or a 401 from the clone/place call
**Cause:** the running user lacks a permission set that grants `SelfOrgOAuthEC-default` (find it with RC-10 Step 7.2), or the `SelfOrgOAuthEC` principal isn't authenticated.
**Fix:** Assign the permission set, then re-authenticate the principal (OAuth recipe step 8).

### Issue: Deploy fails with `Invalid type: RevConnectCallout`
**Fix:** Deploy `RevConnectCallout` in the same pass as the controller (Step 3).

### Issue: `Invalid apiVersion 68.0` on deploy
**Fix:** Lower `<apiVersion>` in the flow and LWC meta files to the org's maximum.

### Issue: "You can't add line items to a ramp schedule group", or "This quote already has N empty ramp segment(s)"
**Cause:** the quote already has a ramp schedule (for example from the native Create Ramp Schedule action) with empty segments.
**Fix:** Remove the existing ramp schedule groups first. Since v2.3, Ramp Lines refuses an already-ramped quote up front ("This quote is already ramped"). To rebuild, use the AI tool with `replaceExistingRamp: true` (RC-36), or start a new quote.

### Issue: "Group ramping is not allowed for One-Time/Evergreen child with Proportional QSM : <product>"
**Cause:** a one-time or evergreen bundle child carries `QuantityScaleMethod = Proportional` (copied from the catalog component). After that, **every** Revenue Cloud update on the quote fails, even a plain PATCH.
**Fix:**
- Delete that quote line directly, then add it again without quantity scaling. The v2.3 `BundleComponentService` (RC-36) already leaves scaling off for one-time and evergreen children on ramp adds.
- If the user added the child through the native configurator and then ramps, the platform refuses the ramp. Name the product, remove the scaling or the line, and ramp again.

### Issue: Rebuild fails with "Enter an end time that's after the start time when the start and end dates are the same"
**Cause:** after `ConvertToNonRampedGroup`, the segment 1 lines kept the old ramp's dates, or a one-time line had an end date.
**Fix:** Use the v2.3 controller. It resets the segment 1 dates and never gives one-time lines an end date. Re-running the rebuild also repairs a quote half-built by an earlier failed run.

### Issue: Year 1 total jumps after a reset (e.g. 165,000 → 370,000)
**Cause:** the quote was repriced between the date reset and the rebuild, so it priced over the old term.
**Fix:** Don't reprice mid-way. Run the rebuild as one call, then reprice.

### Issue: A one-time product inside a term bundle shows up in every year
**Cause:** a controller older than v2.3. The old engine only moved one-time **bundle roots** to a One Time group.
**Fix:** Deploy the v2.3 controller. Step 5b keeps the component in segment 1 only.

### Issue: Term shows 11 / 23 / 35 months, or the quote end date stays at Year 1
**Cause:** an older controller version.
**Fix:** Deploy the controller in this recipe (see Fixes applied).

### Issue: Ramp segment line dates get overwritten after save
**Cause:** an older date-sync flow that doesn't skip segment lines.
**Fix:** Use this recipe's `RLM_QuoteLine_Sync_Dates_From_Quote`.

## Verified upstream (Release 264)
- **Call order** matches upstream: place the lines in one plain group, then EditGroup (IsRamped, SegmentType), then clone the **last** segment group N−1 times, then add the `RampScheduleGroup` parent when multi-schedule is ON. Clone takes at most one group id per call.
- **Wait for pricing to settle between calls.** Upstream waits on `Quote.CalculationStatus` reaching a final value after every mutating call:
  - `CompletedWithPricing`, or `CompletedWithTax` when tax runs, means settled.
  - Anything containing `Failed`, a partial-save value, or an unknown value means stop.
  - More than about 5 minutes counts as a failure.

  To verify on the validation org: confirm `applyGroupRamp` waits between EditGroup, clone and the uplift writes. If it doesn't, add a status check.
- **Uplift.** Upstream sets the per-segment percentage on each line's `QuoteLineItem.UnitPriceUplift`. The mode (`RampUpliftType`, Standard or Compound) goes on the ramp group: the top-level `RampScheduleGroup` when multi-schedule is ON. This controller writes `QuoteLineGroup.UnitPriceUplift`; to verify on the validation org, confirm the line-level uplift ends up as expected. A compound uplift keeps full precision, so add a rounding step if the demo needs cents. After any partial line edit on a compound ramp, run a whole-quote Force reprice and read net prices.
- **`RampIdentifier` is the cross-segment key**, constant per product across all segments. Group read-backs on it, not on `SegmentIdentifier` or `ParentQuoteLineGroupId`.
- **Read-back:**
  ```bash
  sf data query -o "$ORG" -q "SELECT Id, Name, Type, ParentQuoteLineGroupId, IsRamped, SegmentType, SortOrder FROM QuoteLineGroup WHERE QuoteId = '<QUOTE_ID>' ORDER BY SortOrder"
  sf data query -o "$ORG" -q "SELECT QuoteLineGroupId, RampIdentifier, Product2.Name, UnitPriceUplift, NetTotalPrice FROM QuoteLineItem WHERE QuoteId = '<QUOTE_ID>' ORDER BY RampIdentifier"
  ```
  Expect:
  - segments = periods;
  - exactly one `RampScheduleGroup` parent when multi-schedule is ON;
  - lines = products × periods, with every segment-1 `RampIdentifier` present in every segment.

  Sum `NetTotalPrice` for TCV, not `TotalPrice`.
- **Known limit:** a group-ramped bundle added by API with a one-time or evergreen child couldn't be amended or cancelled later in upstream tests. Avoid that shape for a lifecycle demo.
- Source: Revenue Cloud Base Foundations (Apache 2.0), ramped quotes, reviewed 05fd64ac.

## Notes
- Rollback:
  1. Remove the action from the Quote page.
  2. Delete `Quote.Ramp_Lines` and deactivate/delete `Launch_Create_Ramps`.
  3. Delete the LWC and the two controller classes. Keep `RevConnectCallout` if another build uses it.
  4. Deactivate the date-sync flow if it was added by this recipe.
- Billing schedules and downstream billing aren't created by this recipe. They come from the order once the ramped quote is ordered.
- Related recipes: RC-36 AI Quoting Tools (ramp tools on this engine); RevCloud Self-Org OAuth Setup (prerequisite); RLM Renewals, Amendment Upsell & Quote Date Sync (`RLM_EndDate__c` and the date rules); RLM Quote Document Template (a grouped quote document prints one section per ramp segment).

## v2.3 (Dec 18, 2026): guard, rebuild, one-time components in Year 1
- `QuoteRampController` now matches the version proven in the source demo org on Dec 17–18 (live checks: 3 yearly segments with 5% uplift; rebuild to 2 × 18 months; add a one-time product; segment-only product dropped on rebuild; button refused on a ramped quote).
- New in it:
  - the already-ramped guard;
  - Step 5b (one-time components stay in segment 1);
  - `rebuildGroupRamp` with the segment 1 date reset;
  - one-time lines with no end date or period boundary;
  - the `RampException` / `rampError()` pattern;
  - payload builders marked `@TestVisible`;
  - `applyGroupRampInternal` marked `@TestVisible` (library change, so the flow tests can exercise a pre-seeded ramp past the guard).
- Tests:
  - `QuoteRampControllerTest` comes from the source org (catches `Exception`, because tests don't run in an Aura context);
  - `QuoteRampControllerFlowTest` now catches `Exception`, routes its pre-ramped scenarios through `applyGroupRampInternal`, and adds `applyGroupRamp_refusesAlreadyRampedQuote`.
  - In the source org, the 3 ramp test classes passed 41/41. The flow test changes are library edits: run both classes in a ramp-enabled org and expect ≥75% on `QuoteRampController`.
- **AI tools on the same engine:** RC-36 adds `rca_getQuoteRampContext`, `rca_applyQuoteRamp` (with `replaceExistingRamp`) and `rca_addProductToRampSegments`, plus `BundleComponentService`. Deploy RC-31 first.
- **Open:**
  - an engine pre-check that names one-time or evergreen children with Proportional scaling before ramping;
  - a UI rebuild option (the method is ready behind a confirmation).

## v2.1 (Dec 2026)
- Added `QuoteRampControllerFlowTest`: the earlier test class alone gave 32% coverage, which fails a production deploy. Both classes together give 84% (23/23 passing, verified in the source demo org).
- The flow tests seed ramped `QuoteLineGroup` rows and lines with DML **before** `Test.startTest()` (DML before a mocked callout in the same transaction is not allowed). The mock answers by URL (`actions/clone` vs `actions/place`), and can return a 400 "isn't the primary segment" on the first clone to exercise the line-clone fallback.
- Tests read the first active open Opportunity stage instead of assuming `Prospecting`.


## v2.2 note: why RC-31 stays on the callout (Dec 2026)
RC-30 now prices in-org through `QB_SalesTransactionService` (`RevSalesTrxn`). We checked whether the ramp builder could do the same; it can't yet, so **RC-31 still requires RC-10** (Named Credential `SelfOrgNC`, an authenticated principal, and a permission set that grants the principal assigned to demo users).
- **No in-org clone.** `RevSalesTrxn` has only `PlaceSalesTransactionExecutor`, and the org has no clone standard action (checked in the source demo org, API 68). `applyGroupRamp` needs `/actions/clone` for segments 2..N.
- **Callouts can't follow in-org DML.** An in-org place commits nothing until the transaction ends, so any later callout in the same transaction fails with "uncommitted work pending". `applyGroupRamp` places and then clones, so mixing modes would break it.
- **Add Products request.** `addProductToRampSegments` sends `groupRampAction: "AddProducts"` and placeholder `id`s on new lines. The in-org executor has no confirmed parameter for `groupRampAction`, so this path stays on the callout too.
- If a later release adds an in-org clone (re-run the RC-00 org check, `revSalesTrxnAvailable` / clone probe), route every call in `QuoteRampController` through the service at once, never only some of them.
- `QB_SalesTransactionService` is shared with RC-30. Deploying RC-31 next to it is fine; RC-31 doesn't call it.

## v2.2.1 (Dec 14, 2026): proven live
RC-10 was completed in the source demo org using the admin's own permission set `SelfOrgAuth`. The test callout returned 200. The ramp builder then passed the worked example in Step 6 (USD 157,500). Tests: 23/23, `QuoteRampController` 84%, `RevConnectCallout` 91%.
