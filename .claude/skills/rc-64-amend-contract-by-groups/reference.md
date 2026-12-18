# rc-64-amend-contract-by-groups: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "This contract has no active assets to amend."
**Cause:** the assets aren't linked to the contract (no `AssetContractRelationship`). This happens when an order was attached to an existing (pricing) contract instead of a contract created from the quote. Otherwise the assets are cancelled or ended.
**Fix:** create subscription contracts from the quote before ordering. Check `SELECT COUNT() FROM AssetContractRelationship WHERE ContractId = '<id>'`.

### Issue: No groups are offered (only "All related assets" works)
**Cause:** the assets have no `Asset_Group__c`, or the groups belong to another contract or aren't Active.
**Fix:** run the capture backfill from the Asset Groups recipe. Check `Asset_Group__c.Contract__c` and `Status__c`.

### Issue: The quote opens ungrouped
**Cause:** the synchronous replay in `finishAmendment` failed (logged as a warning). The queued replay may still be running.
**Fix:** refresh after a few seconds. Otherwise run `AssetGroupReplayService.replayEachSafely(new Set<Id>{ '<quoteId>' })` and check the debug log.

### Issue: "There is no valid amendment date left before the assets end on …"
**Cause:** the latest asset action is after the earliest asset end date. For example, an earlier amendment was ordered with a start date near the contract end.
**Fix:** renew instead of amending, or amend a subset of groups whose assets end later.

### Issue: The action errors with an unexpected data type for an amend parameter
**Cause:** `initiateAmendment` expects **String** values for record Ids (`amendContractId`, `amendOpportunityId`, `amendRecordId`). Passing an `Id` fails with "Unexpected data type … expected String".
**Fix:** wrap Ids in `String.valueOf(...)`, as this controller does. Remember this when you extend it, for example to pass an opportunity Id.

**Note:** this controller passes `amendContractId` because it only offers assets linked to the contract through `AssetContractRelationship`. `amendContractId` is optional. Pass it only when every asset in `amendAssetIds` is linked to that contract (`AssetContractRelationship`, created when the contract comes from the quote, as in RC-60); otherwise the call fails with "Asset <id> doesn't belong to <contract id>". Without it, the amendment runs on the assets alone (verified Dec 18, 2026).

### Issue: FlexiPage deploy fails on an unrelated component
**Cause:** the page was deployed at an older API version.
**Fix:** deploy the metadata dir with `--api-version "$API_VERSION"`.

## Verified upstream (Release 264)
- **Amend, renew and cancel act on top-level assets only.** Cancelling or renewing a component on its own, or swapping a component asset, was refused. A group selection must resolve to root assets.
- **Don't reprice a cancellation quote after its order is activated** (totals went to 0 upstream). Read values first.
- **Credits follow the selling model on the quote:**
  - One-time: the full price.
  - Evergreen: one period on the quote, but the invoice credits by day.
  - Term Defined: quantity × net unit price × remaining periods, counted from the asset start.

  Quote and invoice values can differ, so state them separately in the demo.
- **After amending a group, read back attributes as well as prices.** A quantity change can reset configured attributes to their CML defaults when the asset's configurator node status is missing (seen upstream). Compare `QuoteLineItemAttribute` on each amendment line with the source asset's attributes.
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes
- **Worked example:** a customer demo org. Groups there are sets of apartment properties, and the picker showed property names per group (Step 2).
- **Companion recipe:** RC-63 Lifecycle · Asset Groups (required).
- **Related:** an "out of date" banner and a Refresh Quote action are useful when several amendments are open on the same contract. Refresh re-runs `initiateAmendment` into the same quote after clearing it; the asset-group replay then rebuilds the groups.
