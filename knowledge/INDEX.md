# Knowledge index

On-demand reference docs. Read one only when its "Read when" fits; skills and agents cite them by id (RC-K#). Nothing here loads automatically.

"Deeper" points to the longer upstream skill in the rlm-base-dev repo (`.cursor/skills/<name>/`), available only when this repo sits at `rlm-base-dev/my-projects/rlm-claude-se`. These docs stay self-contained; the upstream skills are the authority when they disagree.

| Id | Doc | Read when | Deeper |
|---|---|---|---|
| K1 | `rc-k1-product-data-model/` | Defining or debugging a sellable product (Product2, selling models, categories, pricebook entries) | revenue-cloud-data-model |
| K2 | `rc-k2-pricing-references/` | Pricing procedures, decision tables, lookups, stale pricing after a data change | pricing-wiring, decision-tables |
| K3 | `rc-k3-pricing-aggregate-to-quote-field/` | An Aggregate Price element does not populate a custom Quote field | pricing-wiring |
| K4 | `rc-k4-cml-writing/` | Writing or fixing constraint models (CML), bundle rules | constraint-models |
| K5 | `rc-k5-document-templates-data-mappers/` | Document templates, Extract/Transform data mappers, proposal generation fails | document-generation, odt-authoring |
| K6 | `rc-k6-sow-writer-design/` | Designing or explaining the SOW writer (RC-52) | |
| K7 | `rc-k7-quantumbit-demo-pack/` | Standard (QuantumBit) demo: spec overlay, catalog, storyline | qb-demo-script |
| K8 | `rc-k8-context-definitions/` | A field must be visible to pricing, configurator or DocGen; "Invalid tag attribute name key"; context deploy fails | context-service |
| K9 | `rc-k9-assets-and-lifecycle/` | Quote to contract to order to asset chain; amend, renew, asset actions look wrong | renewal-asset-creation |
| K10 | `rc-k10-sales-transaction-api/` | Code that creates or changes quotes or orders; partial saves; line limits | rlm-business-apis |
| K11 | `rc-k11-product-discovery-indexing/` | New products missing from browse/search; index rebuild | |
| K12 | `rc-k12-approval-orchestration/` | Quote approvals, RC-41 rules digest, routing not as expected | |
| K13 | `rc-k13-advanced-approvals/` | Flow Approval Process design and limits | |
| K14 | `rc-k14-catalog-products-branding/` | What the default QuantumBit catalog ships; custom catalog and branding | |
| K15 | `rc-k15-product-creation-order/` | Load order for creating products and pricing | |
| K16 | `rc-k16-usage-products-setup/` | Design-time setup of usage (metered) products | usage-consumption |
| K17 | `rc-k17-recurring-rev-package/` | ARR/TCV/multi-year revenue fields on a quote (RRV_ package) | |
| K18 | `rc-k18-account-asset-portfolio/` | Account-level asset timeline (alm-account package) | |
| K19 | `rc-k19-billing/` | Billing setup decisions and operations: billing schedules, invoices, credit memos, payments | billing-setup, billing-operations |
| K20 | `rc-k20-usage-rating/` | Usage pipeline, rating, rate cards, reading usage numbers correctly | usage-consumption, rate-management |
| K21 | `rc-k21-asset-lifecycle-in-depth/` | Amend, cancel, renew, swap in depth; asset state periods | asset-lifecycle-changes, renewal-asset-creation |
| K29 | `rc-k29-ai-tools-and-playbooks/` | Adding or changing AI-client tools (MCP or Agentforce actions) and the playbooks that drive them | mcp-integration |
| K30 | `rc-k30-usage-product-setup-guide/` | Step-by-step design-time setup of one metered product (meters, grants, rates) with `sf` queries to verify | usage-consumption |

Ids follow the mesh knowledge numbering (K19-K21, K29 are authoritative there). K30 was formerly K19 in this repo; it is kept as a separate how-to because K16 and K20 cover the concepts but not this ordered walkthrough.
