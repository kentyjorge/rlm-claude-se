# Live verification list

Nothing in this repo is verified until it has been run on a live org through Claude Code. The recipes were built and run before the Claude Code conversion; the conversion (paths, `$ORG`, Preflight/Verify/Undo, subagents) has only had static checks (`scripts/lint_skills.py`, `scripts/check_placeholders.py`, `tests/test_orchestrator_dry_run.py`).

Rules: use a scratch or sandbox org on API 68.0 (`scripts/check-org.sh`); record the result and date here; mark a recipe verified only after its own Verify section passes, and its Undo only after Undo was run. Behavior changes to a recipe reset its row to `not run`.

Suggested pass order (each unlocks the next): RC-02, RC-01, RC-10 (+RC-11), RC-20, RC-21, RC-22, RC-30, RC-31, RC-32/35, RC-40, RC-41, RC-50/51/52, RC-61, RC-62, RC-60, RC-63/64, RC-80–83, then `/demo-build` end to end with the standard preset.

| Skill | Live run | Undo | External prerequisites (beyond a Revenue Cloud org) |
|---|---|---|---|
| `rc-00-demo-orchestrator` | not run | draft, untested |  |
| `rc-01-demo-seed-data` | not run | draft, untested |  |
| `rc-02-demo-org-defaults` | not run | draft, untested |  |
| `rc-10-self-org-oauth` | not run | draft, untested | Browser login of the named principal by a person; consumer secret via `.demo/secrets/` file |
| `rc-11-pst-commit-layer` | not run | draft, untested | None beyond org; deploy with RC-32 tests in production |
| `rc-20-catalog-products-pricing` | not run | draft, untested | Browser for index rebuild (Setup UI) |
| `rc-21-usage-based-products` | not run | draft, untested |  |
| `rc-22-partner-pricing` | not run | tested (run live in the source repo) | Salesforce Pricing; partner accounts from RC-01 |
| `rc-23-bundles-configuration-rules` | not run | draft, untested | Bundles and constraint rules; draft recipe |
| `rc-24-usage-rating-run` | not run | draft, untested | Needs rc-21 and rc-67 activated usage assets |
| `rc-30-guided-selling-quote` | not run | draft, untested | Org-side discovery classes (gap G-08); RC-10 only in callout mode |
| `rc-31-ramp-lines-builder` | not run | draft, untested | RC-10 (callout stack) |
| `rc-32-custom-product-list` | not run | draft, untested | Org-side discovery classes (G-08) |
| `rc-33-reconfigure-bundle-line` | not run | draft, untested |  |
| `rc-34-line-editor-row-actions` | not run | draft, untested |  |
| `rc-35-quote-group-workspace` | not run | draft, untested | Linked-object rename decision |
| `rc-40-quote-clauses` | not run | draft, untested |  |
| `rc-41-quote-approval-agent-tools` | not run | draft, untested | Active ApprovalWorkflow orchestration on Quote; RC-10; Salesforce-hosted MCP server and Agentforce/Slackbot connection to expose the tools |
| `rc-42-approval-orchestration` | not run | draft, untested | Draft recipe; validation org only |
| `rc-43-approve-in-slack` | not run | draft, untested | Slack workspace connected to Salesforce by a workspace admin; approvers linked to Slack; Setup browser access; working approval flow |
| `rc-50-quote-document-template` | not run | draft, untested | Document Generation + OmniStudio runtime |
| `rc-51-merged-quote-lines` | not run | draft, untested |  |
| `rc-52-sow-writer` | not run | draft, untested | Einstein generative AI and Prompt Builder |
| `rc-36-ai-quoting-tools` | not run | draft, untested | Apex deploy; MCP server |
| `rc-60-close-won-create-order` | not run | draft, untested | Active `RLM_CreateOrdersFromQuote`; standard `createContract` action |
| `rc-61-renewals-amendment-upsell` | not run | draft, untested |  |
| `rc-62-renewal-quote-from-opportunity` | not run | draft, untested |  |
| `rc-63-asset-groups` | not run | draft, untested |  |
| `rc-64-amend-contract-by-groups` | not run | draft, untested |  |
| `rc-64.1-amend-contract-all-assets` | not run | draft, untested |  |
| `rc-70-admin-demo-call-guide` | not run | draft, untested |  |
| `rc-67-transaction-renewal-history` | not run | draft, untested | places orders; use a disposable org |
| `rc-80-revenue-dashboards` | not run | draft, untested | Revenue Lifecycle Management; dashboard running user |
| `rc-81-arr-sku-insights` | not run | draft, untested | Revenue Lifecycle Management asset data |
| `rc-82-billing-finance-cockpit` | not run | draft, untested | Revenue Cloud Billing enabled |
| `rc-83-account-asset-portfolio` | not run | draft, untested |  |
| `rc-84-billing-run` | not run | draft, untested | Revenue Cloud Billing; after rc-67 |

## Orchestrator
| Check | Status |
|---|---|
| State machine and gates (`tests/test_orchestrator_dry_run.py`) | passes (mock, no org) |
| Subagent dispatch: parallel W1 (A1, A4, A2), `NEEDS:` re-dispatch, A2 serve-requests | not run |
| `/demo-build` standard preset end to end | not run |
| Click Path walk and workbook | not run |
