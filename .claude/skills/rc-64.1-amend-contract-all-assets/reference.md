# rc-64.1-amend-contract-all-assets: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "This contract has no active assets to amend."
**Cause:** there's no `AssetContractRelationship` for the contract. Usually the order was attached to an existing (pricing) contract instead of a contract created from the quote. Otherwise all assets are cancelled or ended.
**Fix:** create subscription contracts from the quote before ordering, and keep pricing contracts separate. Check with `SELECT COUNT() FROM AssetContractRelationship WHERE ContractId = '<id>'`.

### Issue: "There is no valid amendment date left before the assets end on …"
**Cause:** an asset's latest action is on or after the earliest asset end date.
**Fix:** renew instead of amending.

### Issue: The amend fails with "Unexpected data type … expected String"
**Cause:** `initiateAmendment` needs record Ids as **String** (`amendContractId`, `amendOpportunityId`, `amendRecordId`).
**Fix:** keep the `String.valueOf(...)` wrapping when you extend the call, for example to pass an opportunity Id.

**Note:** this controller passes `amendContractId` because it only offers assets linked to the contract through `AssetContractRelationship`. `amendContractId` is optional. Pass it only when every asset in `amendAssetIds` is linked to that contract (`AssetContractRelationship`, created when the contract comes from the quote, as in RC-60); otherwise the call fails with "Asset <id> doesn't belong to <contract id>". Without it, the amendment runs on the assets alone (verified Dec 18, 2026).

### Issue: "Too many assets for one amendment (max 500)."
**Cause:** large contracts.
**Fix:** use RC-64 to amend by asset group, or raise `MAX_ASSETS` carefully. Very large amendments are slow to price.

### Issue: The FlexiPage deploy fails on an unrelated component
**Fix:** deploy the metadata dir with `--api-version "$API_VERSION"`.

## Verified upstream (Release 264)
- **Amend, renew and cancel act on top-level assets only.** The "all assets" selection must pass root assets, not components.
- **Don't reprice a cancellation or renewal quote after its order is activated** (totals went to 0 upstream).
- **After amending all assets, read back attributes as well as prices.** Quantity changes can reset configured attributes to their CML defaults when the asset's configurator node status is missing (seen upstream).
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes
- **Worked example:** built from a customer demo org's Amend Contract work. The group version is RC-64; this lightweight variant was split out for customers who don't use asset groups.
- **Upgrade path:** to amend by group later, install RC-63 (Asset Groups) and RC-64. Replace `Contract.amend_assets_all` on the page with `Contract.Amend_Contract`, which also offers "All related assets".
- **Related:** RC-61 (Renewals, Amendment Upsell & Date Sync) adds an upsell opportunity and the contract end date to new amendment quotes. RC-60 (Close Won, Contract & Create Order) creates contracts from quotes so that asset links exist.
