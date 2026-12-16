# rc-70-admin-demo-call-guide: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: `jq: command not found`
**Cause:** jq isn't installed in the sandbox.
**Fix:** parse `--json` output with `python3 -c "import json,sys; ..."`.

### Issue: `BrokenPipeError` or truncated output when listing flows
**Cause:** large result piped straight into `head` or into Python.
**Fix:** write `--json` output to a file, then filter it with Python.

### Issue: Some flows can't be retrieved (`arcFlow`, `createAmendmentQuote`, `createRenewalQuote`, `runtime_industries_cfg__ProductConfig`)
**Cause:** they come from managed packages or namespaces.
**Fix:** describe them as standard templates. Find the org's own copies (e.g. `RLM_ARC_Assets`) and document those.

### Issue: The BrowseCatalog action isn't in QuickActionDefinition
**Cause:** it's a standard action. It appears only in the FlexiPage dynamic actions (`<value>BrowseCatalog</value>`).
**Fix:** read `Settings:ProductDiscovery` → `discoverProductsFlowNameOrgValue` to find the flow it runs.

### Issue: The ExpressionSetVersion query errors
**Cause:** wrong relationship path (e.g. `ExpressionSetDefinition.DeveloperName`).
**Fix:** use `WHERE ExpressionSet.ApiName = '<name>'`. Describe the object first if unsure.

### Issue: Two active pricing procedure versions with the same start date
**Cause:** a customer version was added beside V1.
**Fix:** state both in the guide, with steps for the customer version. Add a before-the-call check: open a quote line's price waterfall to see which version priced it.

### Issue: A claim from research was wrong
**Cause:** an inference, not a code check. In the Customer guide, the first draft said Clone Group used Place Sales Transaction; the code actually calls the REST Clone Sales Transaction API (`/connect/rev/sales-transaction/actions/clone`) through the named credential `SelfOrgNC`.
**Fix:** grep the controller for `HttpRequest`, `setEndpoint`, `callout:` and `PlaceSalesTransactionExecutor` before writing each row of the pricing table.

### Issue: Local source differs from the org
**Cause:** several people keep copies of the same classes.
**Fix:** check `ApexClass.LastModifiedDate` in the org. If in doubt, retrieve the class from the org and read that.

### Issue: Table column widths ignored (Word/LibreOffice)
**Cause:** python-docx cell widths alone aren't respected.
**Fix:** the generator sets `table.autofit = False`, writes `w:gridCol` widths and sets each cell's width. Keep `widths` totals at 6.9 inches or less.

### Issue: Numbered steps continue across sections (5, 6, 7 … in the second topic)
**Cause:** the Word "List Number" style shares one numbering sequence.
**Fix:** the generator writes manual numbers with a hanging indent for `steps` and topic click paths.

## Notes
- **Standard Revenue Cloud API map** (useful in tables):
  - Quote to order: `createOrdersFromQuote`, `createContract`, `submitOrder`, `createOrUpdateAssetFromOrder`.
  - Lifecycle: `initiateAmendment`, `initiateRenewal`, `initiateCancellation` (also transfer, swap, upgrade, downgrade, roll back).
  - Renewal opps: `getRenewableAssetsSummary`, `syncQuoteOpportunity`; `refreshDecisionTable`; platform event `CreateAssetOrderEvent`.
  - Quote line writes and pricing: Place Sales Transaction (Apex `RevSalesTrxn.PlaceSalesTransactionExecutor.execute`, REST `/connect/rev/sales-transaction/actions/place`).
  - Product Discovery actions: `getProducts`, `findProducts`, `getCategories`, `getRecommendedProducts`.
- When the user asks for recipes or guides about one feature (for example the quote line merge for documents), use the same research-then-document approach, with a Markdown output instead of Word.
- Related references: "Quote Line Merge in Document Generation (Guide)", "RC-60 Lifecycle · Close Won & Create Order", "RC-61 Lifecycle · Renewals, Amendment Upsell & Date Sync".
