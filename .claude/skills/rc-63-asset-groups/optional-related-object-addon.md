# Optional add-on: carry a custom related object through the lifecycle

Use this add-on when the customer links a **custom related object** to quote line groups (for example properties, sites, stores or locations), and those links must follow the groups onto assets and then back onto amendment and renewal quotes.

The quote-side setup is covered by the **RLM Quote Group Workspace (Groups, Linked Records, Line Editor)** recipe: the related object, the junction to QuoteLineGroup, and the UI for linking records. This add-on covers only the lifecycle part.

**How it was done before (Customer):**
- Related object: `Property__c`.
- Quote junction: `Group_Property__c`, with Text fields `Quote_Line_Group_Id__c` and `Quote_Id__c`, a unique `Link_Key__c` (groupId-propertyId), and lookups `Property__c` and `Quote__c`.
- Asset junction: `Asset_Group_Property__c`, with a master-detail to `Asset_Group__c`, a lookup to `Property__c`, and a unique `Link_Key__c`.

The full code is below. To generalise it, rename consistently:

| Customer name | Generic placeholder |
|---|---|
| `Property__c` | `{{RELATED_OBJECT}}` |
| `Group_Property__c` (quote junction) | `{{QUOTE_JUNCTION}}` |
| `Asset_Group_Property__c` (asset junction) | `{{ASSET_JUNCTION}}` |
| `Asset_Group_Properties__r` (child relationship) | `{{ASSET_JUNCTION_REL}}` |
| `AssetGroupPropertyService` | `AssetGroup{{RELATED_LABEL}}Service` |

## How the links flow
1. **Assetization.** `AssetGroupPropertySyncTrigger` calls `syncFromSourceQuotes` when an `Asset_Group__c` is inserted, or when its `Source_Order__c` or `Group_Key__c` changes. It finds the matching quote group on the source order's quote (joined on `Group_Key__c`) and copies that group's links into `{{ASSET_JUNCTION}}`.
2. **Rebuild on an amendment or renewal quote.** When the replay inserts a keyed QuoteLineGroup, `QuoteLineGroupPropertyTrigger` calls `applyToQuoteGroups`. It creates `{{QUOTE_JUNCTION}}` rows on the new group from the asset group's links, but only when the asset group's account matches the quote account.
3. **Safety net.** `QuoteLineItemPropertyTrigger` calls `onLinesInserted`, which queues `syncQuotes` for quotes that receive lifecycle lines (QuoteActionId set). It creates any missing links and repairs quote references. It never deletes links.
4. **Quote lookup.** `GroupPropertyTrigger` calls `fillQuoteFields`, which fills the real `Quote__c` lookup and the group name from the text Ids. Quotes can then show a related list.
5. **Backfill for existing data.** Run `AssetGroupPropertyService.backfill(accountIds)` from anonymous Apex.

## Steps
1. Create `{{ASSET_JUNCTION}}` with:
   - a master-detail to `Asset_Group__c`, with relationship name `{{ASSET_JUNCTION_REL}}`;
   - a lookup to `{{RELATED_OBJECT}}`;
   - a Text(80) `Link_Key__c`, unique and marked as an external Id.
2. Add `Quote__c` (lookup to Quote) and `Quote_Line_Group_Name__c` (Text 255) to `{{QUOTE_JUNCTION}}` if they are missing.
3. Copy the service, its test and the four triggers below, renaming them as in the table. Deploy with `--test-level RunSpecifiedTests --tests AssetGroup{{RELATED_LABEL}}ServiceTest`.
4. Add the new object and fields to the `Asset_Group_Access` permission set.
5. Backfill accounts that already have asset groups: `AssetGroupPropertyService.backfill(new Set<Id>{ '<accountId>' });`
6. Verify:
   - activate an order for a grouped quote that has links, and check that each asset group has `{{ASSET_JUNCTION}}` rows;
   - amend the contract, and check that each rebuilt group has the same linked records.
7. To show linked records in the Amend Contract group picker (companion recipe), restore the related-record query described in that recipe.

## Customer reference code
The full worked code from the original customer build is kept in git-ignored `private/rc-63-asset-groups/` and is not published. Rebuild from the generic steps and rename table above.
