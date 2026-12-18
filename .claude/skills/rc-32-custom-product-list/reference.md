# rc-32-custom-product-list: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Configure does nothing or the configurator never appears from Add Products
**Cause (likely):** the configurator was opened as a second modal nested inside the Add Products modal and ended up hidden. On the original build this couldn't be reproduced after the fix, but it was the observed symptom.
**Fix:** Open the configurator via `RlmConfiguratorModal` (LightningModal) from the component that owns the click, and handle the `save` event yourself. Don't rely on the stock nested launcher.

### Issue: Configure shows on simple products
**Cause:** the gate used only `ConfigureDuringSale`. 179 simple products showed Configure on the source org.
**Fix:** Gate on `Product2.Type = 'Bundle' AND ConfigureDuringSale = 'Allowed'` server-side, as in `RLM_CustomPlpController`.

### Issue: Configurator flow fails at launch with "not a valid data type"
**Cause:** the Apex input type was passed as `apex://ProductConfig.ConfiguratorContext`.
**Fix:** Pass `type: 'Apex'`, the literal string. The flow resolves `ProductConfig__ConfiguratorContext` itself.

### Issue: Configurator rejects the whole root node
**Cause:** a field that doesn't exist on `ProductConfig__SalesTransactionItem` was added to the node.
**Fix:** Only send the fields `buildLaunch` sends. Seed `subscriptionTerm` and `pricingTermUnit` only for `TermDefined` selling models.

### Issue: Duplicate components or missing dates after Save & Exit
See the `.claude/skills/rc-11-pst-commit-layer` troubleshooting section: use configuration SKIP and set dates explicitly.

### Issue: "This quote cannot be edited"
**Cause:** the header is mid-calculation (`CalculationStatus` in progress).
**Fix:** Wait and retry. `RLM_SalesTransactionHeader.isEditable` guards this on purpose.

## Verified upstream (Release 264)
- **Every custom line-editor column field must be mapped in the sales transaction context definition.** If it isn't, edits to that field in the editor aren't saved. Extend the standard context (don't clone it); see RC-K8.
- **Adjustment Type column: editable currency or percent fields only.** A read-only or calculated field causes pricing errors. Start Date or End Date there can reset ramped line dates.
- **Use the Sales Transaction Line Editor** (`runtime_rca:salesTxnLineTable`). Group ramps and *Instant Pricing Active by Default* work only there.
- **Reprice All after any line change made outside the editor** (API, flow, trigger or a manual field update). Those changes invalidate the pricing status.
- **Read-back:** after the change, `sf data query -o "$ORG" -q "SELECT Id, CalculationStatus FROM Quote WHERE Id = '<QUOTE_ID>'"` should show a completed status, and the edited field's value must persist after you reload the page.
- Lines added through the custom product list go in through Place Sales Transaction, so they arrive priced. Any extra field the modal sets afterwards must be in the context definition, or a reprice will drop it.
- Source: Revenue Cloud Base Foundations (Apache 2.0), transaction line editor, reviewed 05fd64ac.

## Notes
- `RLM_CustomPlpController` methods take one JSON string and return `JSON.serialize({isSuccess, errorMessage, ...})`, so errors render in the UI instead of as Aura errors.
- The container's `componentOverrides` and `lightning__dynamicComponent` capability stay disabled. They are gated by an unfinished spike, so leave them as shipped.
- `rollUpBundlePrices` shows a "From" estimate for bundles priced at 0, calculated as the sum of default components at list price. It's an estimate only.
- Next: `.claude/skills/rc-33-reconfigure-bundle-line` reuses `RlmConfiguratorModal` and `buildReconfigureLaunch` to edit an existing bundle.
