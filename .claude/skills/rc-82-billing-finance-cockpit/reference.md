# rc-82-billing-finance-cockpit: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting
| Issue | Fix |
|---|---|
| Cockpit shows zeros | No accounts tagged: run `seed_billing.py load` (or `--tag-billed`). Accounts named `zz…` are always excluded |
| Report type deploy: "Could not find field RLM_Charge_Type__c" | Remove that column from `reportTypes/BD_Invoices_with_Lines.reportType-meta.xml`, then redeploy report types and reports |
| Dashboard deploy: unknown running user | Deploy with `deploy.sh`, or replace `REPLACE_WITH_RUNNING_USER@example.com` yourself |
| Approval process deploy: approver not found | Pass `--approver <active username>` |
| "Nothing to submit" on an invoice | It doesn't meet either approval rule: a draft over $300K or negative, or a posted invoice with a credit request |
| Validate shows "Total: 0" tests | Unchanged classes are skipped in a validate against an org that already has them. Run `sf apex run test --class-names AD_FinanceCockpitControllerTest ... --code-coverage` |
| Dashboards empty right after the deploy | Refresh them. They use organization scope, so the running user needs read access to the billing objects |
| Cash Application empty | No unapplied processed payments. See the Cash Application demo note in Step 5 |
