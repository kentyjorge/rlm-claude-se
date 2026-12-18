# rc-43-approve-in-slack: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Retrieve fails: "did you mean ChannelLayout"
**Cause:** `SlackRecordLayout` isn't in the Metadata API, so the layouts can't be retrieved or deployed.
**Fix:** Build them in Setup (Steps 2–3). Keep the field lists in `slack-layouts.example.json`.

### Issue: Tooling read returns `JSON_PARSER_ERROR` ("Cannot invoke java.lang.Boolean.booleanValue() because value is null")
**Cause:** A platform serialization bug on the `Metadata` field in JSON. The CLI query also crashes with "Cannot read properties of undefined".
**Fix:** Query without `Metadata`, or read the record as XML (`--header "Accept: application/xml"`). The field list isn't exposed by the API at all, so read it in Setup.

### Issue: The approver gets no card or no buttons in Slack
**Cause:** Sales Cloud for Slack is off, the Salesforce for Slack app isn't installed and connected, or the approver hasn't linked their Slack account.
**Fix:** Complete Step 4.

### Issue: Fields are missing on the card
**Cause:** The approver's profile isn't assigned the layout (stage 4), or the approver lacks field-level security.
**Fix:** Assign the profile, and grant read access to the fields.

## Notes
- **Rollback:** Setup → Object Manager → *Object* → Slack Record Layouts → row menu → **Delete**. Nothing else depends on the layouts.
- The layout list's row menu also has **Update Assignments**, for changing profiles later.
- Related recipes:
  - RC-40 Deal Desk · Quote Clauses (quote terms)
  - the quote approval build (discount bands and approver steps) that produces the Approval Work Items shown here

## Field notes (the source demo org, Dec 15, 2026)
- Built `QB_ApprovalWorkItem_Slack` (fields as in Step 2) and `QB_Quote_Slack` (Quote Name, Quote Currency, Account Name, Approval Level, Discount Percent, Payment Terms, Start Date, Status), both recordcrud, no actions, and both assigned to System Administrator + RLM Sales Operations.
- The display-mode defaults on stage 2 already matched the Quote table; no edits were needed.
- Slack Apps Setup state: Terms agreed. Still to do: Slack app and user permissions, apps installed and connected, Sales Cloud for Slack setup. These are user / Slack admin tasks, so the live approval is talk track until they're done.
