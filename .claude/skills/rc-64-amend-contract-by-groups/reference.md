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

### Issue: FlexiPage deploy fails on an unrelated component
**Cause:** the page was deployed at an older API version.
**Fix:** deploy the metadata dir with `--api-version "$API_VERSION"`.

## Notes
- **Worked example:** the Customer demo org (originally `CustomerContractAmendController` and LWC `customerAmendContract`). Groups there are sets of apartment properties, and the picker showed property names per group (Step 2).
- **Companion recipe:** "RLM Asset Groups: Keep Quote Line Groups Through Assets, Amendments and Renewals" (required).
- **Related:** an "out of date" banner and a Refresh Quote action are useful when several amendments are open on the same contract. Refresh re-runs `initiateAmendment` into the same quote after clearing it; the asset-group replay then rebuilds the groups.
