# rc-41-quote-approval-agent-tools: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: The preview summary says "Preview API unavailable (…)" or the result is always empty
**Cause:** one of these:
- The Named Credential principal isn't authenticated.
- The user has no External Credential principal access.
- The flow API name is wrong.

**Fix:** Re-authenticate the `SelfOrgOAuthEC` principal (RevCloud Self-Org OAuth Setup, step 8), assign `SelfOrg_OAuth_Callout_Access` to the user (Step 1.3), and check `FLOW_API_NAME`. A 401 points at authentication; a 404 points at the path or version.

### Issue: "All active Savepoints must be released before making callouts"
**Cause:** the preview callout ran after DML, or after a savepoint, in the same transaction. For example, Explain was called, then Preview, in one Apex run.
**Fix:** Always preview first. Tool calls from an agent are separate transactions, so this only shows up in scripts and tests.

### Issue: Preview lists fewer steps than the live approval creates
**Cause:** the Preview API can under-report steps gated by background evaluation.
**Fix:** After submitting, Preview reads the live submission's work items (`source = liveSubmission`). Tell the agent the preview is a simulation.

### Issue: Submit fails ("Could not submit quote for approval")
**Cause:** the orchestration's input variable names differ from `recordId`, `submitter` and `submissionComments`, or the flow isn't active.
**Fix:** Step 0 check; adjust the inputs map.

### Issue: Explain returns no reasons, or its what-if misses payment-terms and Legal approvals
**Cause:** `ExplainQuoteApprovalsAction` reads specific data-subflow outputs (`IsRuleRouted`, `RuleReasons`, `DealDeskRequired`, …; renamed from the source build). In the source org's v12 subflow those outputs were removed, so its "why" only reflects the discount level.
**Fix:** Use `GetQuoteApprovalContextAction` with a rules digest. Only keep Explain if your subflow returns the variables in `approval-flow-contract.json`.

### Issue: Preview, Explain or Submit use an old approval level after a discount change
**Cause:** `Quote.RLM_Approval_Level__c` is a MAX roll-up of `QuoteLineItem.RLM_Approval_Level_Calc__c`, which only pricing sets. Preview, the orchestration and the data subflow all read the stored value.
**Fix:** Reprice first (`rca_repriceQuote`, RC-36), then preview or submit. Variant B's what-if is computed from the thresholds and labelled as an estimate until the quote is repriced.

### Issue: Quote.Status stays Draft after a successful submit
**Cause:** the ApprovalSubmission is InProgress with its work items, but the orchestration's "set status Pending" step updates a different field, or runs later (seen in the source org, Dec 17, 2026).
**Fix:** Check `ApprovalSubmission.Status` and the `ApprovalWorkItem` records rather than `Quote.Status`. If the demo needs the status, check that step in the orchestration (RC-K12).

### Issue: The agent reports approvals that aren't part of the current process
**Cause:** test quotes keep open work items from earlier orchestration versions (in the source org, obsolete steps from v6).
**Fix:** Recall or ignore old submissions. The instructions tell the agent not to present them as current.

### Issue: The agent approves or rejects for someone else
**Fix:** Approval actions run as the signed-in user, so only the actual approver can act. The agent should name the approver from the preview rather than retry.

## Notes
- **Code provenance.**
  - `QuoteApprovalService`, Preview, Explain and Submit are copied from the source org with customer-specific names neutralised: the rule-routing outputs are now `IsRuleRouted`, `RuleApprovalLevel` and `RuleReasons`. Behaviour is unchanged.
  - `GetQuoteApprovalContextAction` was written for this recipe. It compiled cleanly in a check-only deploy, and its logic was run read-only against the source org (quote 00000292, 2 approvals). Its unit tests didn't run in that check-only deploy, so run them on first deploy.
- **Security.** The actions are `with sharing`. Header fields are validated against the Quote schema and field access before the dynamic query, and the context action does no DML.
- **Quoting server and playbooks:** RC-36 adds the ramp, reprice and deal-evaluation tools for the same MCP server, plus AI-client and Slack playbook templates. Their approval steps are: reprice → preview → explain/what-if → submit on an explicit yes. Change tools and playbook rows together (RC-K29).
- **Pairs with:** the *Quote Clauses Setup and Workflow* recipe (the clause checkboxes that drive the Legal chain) and the standard Revenue Cloud MCP server (`reviewApprovalWorkItem`, `recallApprovalSubmission`) for approving and recalling from Slack.
- **Rollback:**
  1. Remove the MCP tool entries.
  2. Delete the action classes, then `QuoteApprovalService` and the tests.
  3. Leave the RevCloud credential stack (`RevCloud`, `SelfOrgOAuthEC`, `SelfOrgNC`) in place. It is shared with other Revenue Cloud builds (guided selling, ramp lines) and is owned by the RevCloud Self-Org OAuth Setup recipe.
