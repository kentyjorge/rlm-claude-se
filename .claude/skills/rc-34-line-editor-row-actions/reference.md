# rc-34-line-editor-row-actions: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: The dropdown is clipped by the table's scroll container
**Cause:** the menu renders inside an `overflow` wrapper.
**Fix:** Set `menu-alignment="auto"`, or allow `overflow: visible` on the wrapper.

### Issue: Columns misaligned after adding the actions column
**Cause:** a full-width `colspan` wasn't bumped.
**Fix:** Increase every group header and empty-state `colspan` by 1.

### Issue: "Delete is only available for parent and standalone lines."
**Cause:** working as designed. The line is a bundle component.
**Fix:** Remove it through Configure on its parent, or delete the parent.

### Issue: Quote shows Transaction Incomplete after a delete
**Cause:** the lines were deleted with direct DML.
**Fix:** Delete through PST with a header PATCH in the same graph, as `deleteLineRecords` does.

### Issue: Row action fires while inline edits are pending
**Fix:** The `hasPendingEdits` guard in `handleRowAction` blocks it with a clear message. Keep it.

## Verified upstream (Release 264)
- **Every custom line-editor column field must be mapped in the sales transaction context definition.** If it isn't, edits to that field in the editor aren't saved. Extend the standard context (don't clone it); see RC-K8.
- **Adjustment Type column: editable currency or percent fields only.** A read-only or calculated field causes pricing errors. Start Date or End Date there can reset ramped line dates.
- **Use the Sales Transaction Line Editor** (`runtime_rca:salesTxnLineTable`). Group ramps and *Instant Pricing Active by Default* work only there.
- **Reprice All after any line change made outside the editor** (API, flow, trigger or a manual field update). Those changes invalidate the pricing status.
- **Read-back:** after the change, `sf data query -o "$ORG" -q "SELECT Id, CalculationStatus FROM Quote WHERE Id = '<QUOTE_ID>'"` should show a completed status, and the edited field's value must persist after you reload the page.
- Row actions that update line fields directly count as off-editor changes, so follow them with Reprice All (or call Place Sales Transaction).
- Source: Revenue Cloud Base Foundations (Apache 2.0), transaction line editor, reviewed 05fd64ac.

## Notes
- By design there's no menu on component rows, so a single component can't be deleted from the grid. If the user wants component-level delete, add a `delete` item for components that deletes just that line and its relationship, and confirm the pricing behaviour first.
- The confirm dialog names the product, which makes it far harder to delete the wrong line.
- Deletes are capped at depth 5 of nesting, consistent with the reconfigure walk.
