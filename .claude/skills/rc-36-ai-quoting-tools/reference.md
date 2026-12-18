# rc-36-ai-quoting-tools: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: The client still shows the old tool list or old inputs
**Fix:** Reconnect the connector and list the tools again. Server definition changes don't reach an open connection.

### Issue: Server definition deploy fails on an `aa:apex-...` identifier
**Cause:** the class isn't deployed yet, or it has no `@InvocableMethod`.
**Fix:** Deploy the classes first (Step 2), then the server definition.

### Issue: `rca_applyQuoteRamp` says the quote is already ramped
**Fix:** Expected. Confirm the rebuild with the user, naming the products that will be removed, then pass `replaceExistingRamp: true`. For small changes (dates, uplift, one product in one year), edit the quote directly.

### Issue: An added ramp product has an unexpected quantity (e.g. 5)
**Cause:** `quantity` wasn't passed, so the bundle component's catalog quantity was used.
**Fix:** Always pass `quantity`.

### Issue: "Group ramping is not allowed for One-Time/Evergreen child with Proportional QSM : <product>"
**Cause:** a one-time or evergreen bundle child carries Proportional quantity scaling. Every Revenue Cloud update on that quote then fails.
**Fix:**
- `BundleComponentService` (this recipe) leaves scaling off for such children on ramp adds.
- If the line came from the native configurator, delete it directly, re-add it without scaling, then ramp.
- See RC-31 Troubleshooting.

### Issue: Preview or explain shows approvers that don't match the discounts
**Cause:** the stored approval level only refreshes on reprice (RC-K12).
**Fix:** Call `rca_repriceQuote`, then preview again.

### Issue: Deal evaluation returns no comparables
**Cause:** no other quote shares 3 or more products with this one.
**Fix:** Say so and use `rca_explainQuoteApprovals` instead. With a thin history, seed more quotes (RC-67).

### Issue: Test data errors in a stricter org
- Components under a static bundle must be default components. The tests use `ConfigureDuringSale = 'Allowed'` plus a ProductComponentGroup.
- Updating a QuoteLineItem that still carries `IsPrimarySegment` or `DoesAutomaticallyRenew` fails with "fields being inaccessible". Set the discount on insert, or update a fresh sObject with only Id and the changed field.
- `System.assertEquals(x, y, null)` throws "Argument 3 cannot be null". Always pass a message.

## Notes
- **Write tools ask first.**
  - `rca_applyQuoteRamp` needs an explicit confirm input to rebuild.
  - `rca_addProductToRampSegments` writes immediately, so the playbook does a dry run before calling it.
  - `rca_getQuoteRampContext` and `rca_evaluateQuoteDeal` never write.
- **Reprice after every ramp or product change.** The ramp tools end their message with "Reprice the quote next."
- **Not ported yet (candidates).** These are compare quotes, search quoteable products, add product to bundle (BundleComponentService is already here), product attributes, guided quote build (`rca_buildGuidedQuote`, registered as a **planned tool**: RC-30's builder exists, but no tool entry is shipped or tested yet), and generate quote document. Follow RC-K29 when adding one.
- **Rollback.** Remove the entries from the server definition and redeploy it, then delete the 10 classes. RC-31 stays.
- **Related:** RC-31 (engine), RC-41 (approval tools), RC-43 (approve in Slack), RC-K10 (ramp action rules), RC-K12 (approval level and reprice), RC-K29 (tool and playbook design).
