# rc-63-asset-groups: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: The amendment quote shows all lines in one group or ungrouped
**Cause:** the replay didn't run, or the assets have no `Asset_Group__c` (orders activated before deploy, or the capture flow inactive).
**Fix:** check the flow is active. Run the Step 5 backfill, then `replayEachSafely` on the quote.

### Issue: The replay seems to do nothing right after "Amend"
**Cause:** it runs as a queueable after the lines are inserted, which can take a few seconds.
**Fix:** refresh the page. Buttons that need groups immediately should call `AssetGroupReplayService.replay` synchronously after the amend (the Amend Contract recipe does this in `finishAmendment`).

### Issue: The order group key isn't saved
**Cause:** order item groups on activated orders can be locked.
**Fix:** none needed. That update is best effort (`Database.update(..., false)`), and the asset group gets its key from the quote group.

### Issue: Ramp-deal groups aren't rebuilt by this code
**Cause:** this is by design. Ramp segments and containers are excluded because Revenue Cloud regenerates them itself.

### Issue: The group insert fails on Type
**Cause:** quote and order groups use different restricted Type values (`CPQQuoteGroup` vs `CPQOrderGroup`).
**Fix:** the replay translates these and falls back to `CPQQuoteGroup`. Check the picklist values (Step 2) if errors appear in the debug log.

### Issue: Assets aren't linked to the contract
**Cause:** the contract wasn't created from the quote; for example, the order was attached to an existing pricing contract.
**Fix:** create the subscription contract from the quote before ordering. Keep pricing contracts separate.

### Issue: Refresh tooling clears quote groups and lines
**Note:** delete the old groups before re-running the amend. Kept groups can leave the platform referencing a stale group Id ("Invalid or missing" errors). The replay recreates them from the keys.

## Verified upstream (Release 264)
- **Read attributes as well as prices after every amendment.** Upstream saw a quantity change on an amendment line, placed with rules on, reset the line's attributes to their CML defaults. The likely cause is a missing **configurator node status** on the source asset's action-source rows. With the node status present, answers held across repeated amendments and a renewal. After each activation in a multi-step demo, read the root asset's latest action-source rows.
- **Constraints apply to amendments.** A rule can remove a line silently, a swap can add a required line dated today, and a Force edit can flip untouched lines to Amend. Read every line's quantity change, dates and `QuoteAction.Type`, not just the total.
- **Read-back:** `sf data query -o "$ORG" -q "SELECT Id, Product2.Name, Quantity, StartDate, EndDate FROM QuoteLineItem WHERE QuoteId = '<AMEND_QUOTE_ID>'"`, then compare each line's attributes (`QuoteLineItemAttribute`) with the source asset's attributes.
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes
- **Worked example:** a customer demo org. Groups are sets of apartment properties; 72 asset groups, with `Asset.Asset_Group__c` on all 904 assets.
- **Companion recipe:** "RLM Amend Contract: All Assets or Selected Asset Groups" uses `Asset_Group__c` to let reps amend only some groups.
- **Related recipe:** "RLM Quote Group Workspace (Groups, Linked Records, Line Editor)" covers grouping on the quote and linking related records to groups.
- Everything runs without sharing, because it mirrors data the user already created during system processes (assetization, amend). All entry points are bulkified and idempotent.
