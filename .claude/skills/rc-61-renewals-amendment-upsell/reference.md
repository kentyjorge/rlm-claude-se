# rc-61-renewals-amendment-upsell: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Renewal fails with "All assets in a request must have values for RenewalTermUnit and RenewalTerm"
**Cause:** at least one asset on the contract (often a bundle parent, a child or one-time hardware) has blank RenewalTerm/RenewalTermUnit.
**Fix:** Step 6. Set the term on all of the contract's assets, then fix the defaults at the source.

### Issue: Renewal opportunity products not created or updated (UnitPrice/TotalPrice error)
**Cause:** the cloned renewal-opportunity flow assigns both UnitPrice and TotalPrice on OpportunityLineItem.
**Fix:** Step 5. Remove the TotalPrice assignments.

### Issue: Evergreen quote lines get an end date after repricing
**Cause:** the standard `Quote.EndDate` is populated, and native repricing copies it onto Evergreen lines.
**Fix:** Step 7. Clear Quote.EndDate, use RLM_EndDate__c, and stop any code that writes the standard field.

### Issue: Quote line saves loop or every line is rewritten on each save
**Cause:** a date flow compares the line EndDate with the always-blank standard `Quote.EndDate`, so the condition is always true. This bug is in the source demo's `QuoteLine_Create_Updates`; it is fixed in this recipe's `RLM_QuoteLine_Sync_Dates_From_Quote`. Two flows writing line dates cause the same symptom.
**Fix:** Use this recipe's flow only, and deactivate any other line-date flow (Step 1).

### Issue: Amendment quote end date keeps resetting to the contract end date
**Cause:** the condition checks the standard `Quote.EndDate IsNull`, which is always true, instead of `RLM_EndDate__c IsNull`. This bug is in the source demo's `Quote_Created_and_Updated`; it is fixed in `RLM_Amendment_Quote_End_Date_From_Contract`.
**Fix:** Use this recipe's flow. Its end-date check is `RLM_EndDate__c IsNull`.

### Issue: Net-new amendment products don't show on the renewal opportunity
**Cause:** one of the following:
- The order isn't Activated or has no ContractId.
- The order's quote isn't an amendment (`OriginalActionType ≠ Amend`).
- The product isn't TermDefined.
- The quantity is ≤ 0.
- No renewal opp is found (Contract.Renewal_Opportunity__c blank, and no open opp on the account with CloseDate = Contract.EndDate).
- The renewal opp is closed or on another price book.

**Fix:** Set `Contract.Renewal_Opportunity__c` manually for the demo contract, or align the renewal opp CloseDate with Contract.EndDate. The flow runs asynchronously, so wait a moment and check Setup → Paused and Failed Flow Interviews.

### Issue: Upsell opportunity not created
**Cause:** the amendment quote already has an OpportunityId, or `{{UPSELL_STAGE}}` / `{{UPSELL_TYPE}}` aren't valid picklist values (check failed flow interviews).
**Fix:** Correct the picklist values in the flow (Step 1). Note the flow only fires for quotes without an opportunity.

### Issue: "Renewal Quote" shows "No Renewable Assets"
**Cause:** the assets have no RenewalTerm, or none of the asset products are on the opportunity's products. The flow matches assets to OpportunityLineItem.Product2Id.
**Fix:** Step 6, and make sure the renewal opp has its products (created by the base renewal-opportunity flow).

## Verified upstream (Release 264)
- **Don't reprice a renewal quote after its order is activated.** A Force reprice after activation set renewal (and cancellation) totals to 0 in upstream tests. The date-sync flows here change dates, not prices; don't add a reprice step to them.
- **Renewal prices land on detail rows.** On renewal, cancellation and negative amendment lines, the unit price moves to `QuoteLineDetail` / `OrderItemDetail` and the parent `UnitPrice` is null. Read the detail rows or `GrandTotal` when checking a renewal, not the line-level `UnitPrice`.
- **Read-back:** `sf data query -o "$ORG" -q "SELECT QuoteLineItemId, UnitPrice, Quantity, TotalPrice FROM QuoteLineDetail WHERE QuoteLineItem.QuoteId = '<RENEWAL_QUOTE_ID>'"`
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes
- Flows 2 and 3 use the AsyncAfterCommit path, so they work however the amendment is created: ARC actions, the Transaction Line Editor or the API.
- **Amendment quote caution:** any custom tool that "syncs a quote to target quantities" must not DELETE or PATCH amendment lines tied to existing assets; Place Sales Transaction rejects or misapplies it. Change those lines by delta, or use the standard amendment editor. Only add genuinely new products as new lines.
- Source demo: a customer Revenue Cloud demo (Nov 2026). `SOURCE_*.flow-meta.xml` are the original flows before the fixes in this recipe.
