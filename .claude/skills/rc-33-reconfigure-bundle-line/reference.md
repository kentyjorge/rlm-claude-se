# rc-33-reconfigure-bundle-line: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Save returns "no changes" although an option was clicked
**Cause:** in browser-driven testing, the add-on click didn't register, so the configurator returned an unchanged tree. The save path itself was correct.
**Fix:** Verify the option's checkbox is checked before Save & Exit, then retry.

### Issue: Grand Total in the page header doesn't update
**Fix:** Step 4 (`notifyRecordUpdateAvailable` + `RefreshEvent`).

### Issue: "The tree must describe the bundle being reconfigured" / root not found
**Cause:** the `lineId` passed isn't the bundle root (it's a component), or the context came from a different line.
**Fix:** Show Configure only when `isConfigurable` is true (root lines), and pass that row's id.

### Issue: Duplicate components after save
**Cause:** the reconfigured tree was committed with configuration FORCE.
**Fix:** Use `RLM_PlaceSalesTransaction.commitConfigured` (SKIP) only.

## Notes
- The diff never deletes the root implicitly. Deleting the whole bundle is the Delete Line action in `.claude/skills/rc-34-line-editor-row-actions`.
- New components are created in the root line's Quote Line Group.
- Relationship walk depth is limited to 5 levels, with a seen-set to avoid cycles.
