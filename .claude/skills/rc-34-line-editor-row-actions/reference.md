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

## Notes
- By design there's no menu on component rows, so a single component can't be deleted from the grid. If the user wants component-level delete, add a `delete` item for components that deletes just that line and its relationship, and confirm the pricing behaviour first.
- The confirm dialog names the product, which makes it far harder to delete the wrong line.
- Deletes are capped at depth 5 of nesting, consistent with the reconfigure walk.
