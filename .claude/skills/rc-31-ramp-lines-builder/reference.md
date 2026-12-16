# rc-31-ramp-lines-builder: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "We couldn't access the credential(s)" or a 401 from the clone/place call
**Cause:** the running user lacks a permission set that grants `SelfOrgOAuthEC-default` (find it with RC-10 Step 7.2), or the `SelfOrgOAuthEC` principal isn't authenticated.
**Fix:** Assign the permission set, then re-authenticate the principal (OAuth recipe step 8).

### Issue: Deploy fails with `Invalid type: RevConnectCallout`
**Fix:** Deploy `RevConnectCallout` in the same pass as the controller (Step 3).

### Issue: `Invalid apiVersion 68.0` on deploy
**Fix:** Lower `<apiVersion>` in the flow and LWC meta files to the org's maximum.

### Issue: "You can't add line items to a ramp schedule group", or "This quote already has N empty ramp segment(s)"
**Cause:** the quote already has a ramp schedule (for example from the native Create Ramp Schedule action) with empty segments.
**Fix:** Remove the existing ramp schedule groups first. Re-running Ramp Lines on an already-ramped quote isn't supported.

### Issue: Term shows 11 / 23 / 35 months, or the quote end date stays at Year 1
**Cause:** an older controller version.
**Fix:** Deploy the controller in this recipe (see Fixes applied).

### Issue: Ramp segment line dates get overwritten after save
**Cause:** an older date-sync flow that doesn't skip segment lines.
**Fix:** Use this recipe's `RLM_QuoteLine_Sync_Dates_From_Quote`.

## Notes
- Rollback:
  1. Remove the action from the Quote page.
  2. Delete `Quote.Ramp_Lines` and deactivate/delete `Launch_Create_Ramps`.
  3. Delete the LWC and the two controller classes. Keep `RevConnectCallout` if another build uses it.
  4. Deactivate the date-sync flow if it was added by this recipe.
- Billing schedules and downstream billing aren't created by this recipe. They come from the order once the ramped quote is ordered.
- Related recipes: RevCloud Self-Org OAuth Setup (prerequisite); RLM Renewals, Amendment Upsell & Quote Date Sync (`RLM_EndDate__c` and the date rules); RLM Quote Document Template (a grouped quote document prints one section per ramp segment).
