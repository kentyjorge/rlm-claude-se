# rc-42-approval-orchestration: reference

Moved out of SKILL.md to keep it short. Read for background.

## Notes
- Keep thresholds in one place. Upstream notes that policy is hardcoded in the flow conditions and recommends externalising thresholds before adding a third dimension beyond Discount and Finance. For a demo, inline is fine; for a customer build, use a custom metadata or decision table.
- General pattern: `knowledge/rc-k12-approval-orchestration/` (RC-K12 §4). Platform reference: `knowledge/rc-k13-advanced-approvals/` (RC-K13).
- Status: draft. It closes G-07 once validated on an org.

Source: Salesforce Revenue Cloud Base Foundations (Apache 2.0), advanced approvals and the post-approvals metadata, reviewed 05fd64ac. Paraphrased in our own words.
