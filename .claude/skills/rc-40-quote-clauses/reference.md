# rc-40-quote-clauses: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Clause category deploy fails, or the category record can't be inserted
**Cause:** `ClauseCatgConfiguration` is metadata only, and it rejects a `<language>` element.
**Fix:** Deploy the XML from Step 1 without `<language>`. Use the Id returned by the tooling query as `DocumentClauseSet.Category`.

### Issue: Inserting a clause with Status = Active is rejected
**Fix:** Insert it as Draft, then update it to Active in a second DML (Step 2).

### Issue: A clause can't be added to quotes, or doesn't appear in Quote Terms (`IsEligibleForTerms = false`)
**Cause:** The clause has merge tokens (`DocumentClauseContentToken`).
**Fix:** Delete the tokens **one record at a time**; deleting them in a bulk script hit an internal server error. Then rewrite the text with the literal values. Check `IsEligibleForTerms = true`.

### Issue: "Variable does not exist: tmpVar1" / CANNOT_EXECUTE_FLOW_TRIGGER on every quote save, which also stops approvals
**Cause:** The Apex filtered the formula field `RLM_Product_Family__c` together with a bind variable in SOQL. Run from a flow, that fails.
**Fix:** Read `Product2.Family` and evaluate it in Apex, as in the supplied class. Keep the `try/catch` in the invocable so a clause failure is logged and never blocks the save.

### Issue: Duplicate clauses on the quote
**Fix:** The class checks existing `QuoteClause.DocumentClauseId` before inserting. Don't add a second flow or process that also creates clauses.

### Issue: The payment-terms clause isn't swapped when the terms change
**Cause:** The old clause wasn't added by the automation (a different `Reason`), so it's treated as hand-added and kept on purpose.
**Fix:** Remove it manually in Quote Terms, or keep `AUTO_REASON` consistent across versions.

### Issue: Apex compile error on QuoteClause, or the deploy is rejected for coverage
**Fix:** Use API version 68.0 in the class meta files. In production, deploy with `RunSpecifiedTests` and the test class, after the clauses exist.

### Issue: The generated document shows no clauses, or tags break after a mapper change
**Fix:** See Step 6. Don't rename mapper nodes the uploaded template uses; activate a new template version after changing mappers.

## Notes
- **Product family on the line flow (customer run, Dec 2026):** some orgs have no `QuoteLineItem.RLM_Product_Family__c` formula field. Before deploying `{{PREFIX}}_Quote_Clauses_On_Services_Line`, check with `sf sobject describe -s QuoteLineItem`. If the field is missing, change the flow's two entry conditions from `$Record.RLM_Product_Family__c` to `$Record.Product2.Family`.
- **Printing on the quote document:** a quote document whose extract maps `QuoteClause` (Name, ClauseContent) prints the clauses with no template change. The RLM Quote Document Template: Clone, Rebrand & Test recipe's `Clause` section does this under "SPECIAL TERMS". Existing quotes pick up clauses the next time a driving field (payment terms or the clause checkboxes) changes.
- **Rollback, in this order:**
  1. Deactivate the two flows.
  2. Delete the Apex class and test.
  3. Delete the auto-added `QuoteClause` records if wanted (filter on `Reason`).
  4. Delete the clauses (only possible if they're unused), then the clause set.
  5. Remove the category metadata.
  6. Remove the permission set and the two fields.
- **Related approvals.** In the source org, the Smart Approval process routes a quote to Legal when either clause checkbox is checked. Only the checkbox triggers Legal; a clause added by hand without the checkbox doesn't.
- **Language.** Keep clause text in plain sentences and put the variable parts (days, months, hours) in the text itself. That makes clauses easy to review and keeps them terms-eligible.
- **Source build.** customer demo org, November 2026. 6 clauses; 179 auto-added quote clauses at the time of capture; flows *QC Quote Clauses - On Quote Save* (v2) and *QC Quote Clauses - On Services Line* (v1).
