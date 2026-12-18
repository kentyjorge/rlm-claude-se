---
name: rc-23-bundles-configuration-rules
description: "Use when adding a configurable bundle with configuration rules (require, exclude, recommend, quantity; CML constraint model) to a QuantumBit-style catalog and proving it on a quote. Draft, not yet validated on an org. Not for simple products or level pricing (use RC-20)."
---

# RC-23 Catalog · Bundles & Configuration Rules (CML)

> **Status: DRAFT, not yet validated on an org.** Built from the QuantumBit bundle model and the upstream catalog and constraint rules measured on Release 264. Validate it on the user's validation org before RC-00 marks it Standard. It closes G-03 once validated.
> Source: Salesforce Revenue Cloud Base Foundations (Apache 2.0), product catalog modeling and constraint models, reviewed 05fd64ac. Paraphrased in our own words. Pairs with RC-K4 (CML writing) and RC-K1 (product data model).

## Overview
This recipe adds a configurable bundle with configuration rules (require, exclude, recommend and quantity rules) to a QuantumBit-style catalog, and proves it on a quote. It is the tested companion to RC-20, which covers simple products, attributes and level pricing.

Use AskUserQuestion at conflicts (an existing constraint model or product with the target name) and before anything destructive (replacing a model, deactivating a version, deleting records). Subagent-run steps can't ask the user: stop and report instead.

## Modelling decisions (decide these before building)
1. **Product type first.** `Product2.Type` (simple or Bundle) can't be changed later, except a one-way simple → Bundle conversion. Plan a wrong choice as a new product.
2. **Attribute or product?** A choice is an **attribute** unless something downstream needs its own record (SKU, price book entry, selling model, asset, fulfilment line or category placement). If it does, it's a **product**: a component or a variation.
3. **Components sit under groups**, never directly under the root, and groups nest at most two levels. Component cardinality counts quantity. Group cardinality behaves like a count of **lines** at run time, so keep each component on one line.
4. **Attributes reach a product only through its classification.** Put a price-driving attribute on the classification the price adjustment names. Don't override it in a bundle context.
5. **Selling model:** one `ProductSellingModelOption` per model, with at most one default. Price book entries carry the selling model.
6. **`IsAssetizable` on the root governs every child.** It decides whether amend, renew and cancel (RC-61–64) can act on the sale.
7. **Category codes must be unique org-wide**, compared without regard to case.

## Prerequisites
- RC-20 has run (catalog, classifications and pricing in place), or the QuantumBit catalog is present.
- Product Configurator enabled; the constraint engine set to use CML rules.
- The sales transaction context definition includes the attributes the rules test (see RC-K8).
- No direct `QuoteLineItem` / `OrderItem` DML: the Step 5 quote is placed through Place Sales Transaction (RC-11).

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
sf data query -o "$ORG" -q "SELECT Id, ApiName, UsageType FROM ExpressionSet WHERE UsageType = 'Constraint'"
sf data query -o "$ORG" -q "SELECT Id, Name, Type, ConfigureDuringSale, IsAssetizable FROM Product2 WHERE Name = '<BUNDLE_ROOT>'"
```
Check every item under Prerequisites against the org. If a constraint model with the target name exists, compare it with yours and ask the user (AskUserQuestion) before replacing it.

## Build

### Step 1: Build the bundle structure
Create the following, in this order:
- the root product (`Type = Bundle`, `ConfigureDuringSale = Allowed`);
- the groups (`ProductComponentGroup`);
- the components (`ProductRelatedComponent`, with Sequence set, because Sequence is part of the composite key);
- cardinality on components and groups;
- the classification attributes the rules will read.

Load parents before children (see RC-K15).

### Step 2: Write the CML
Start from the QuantumBit pattern:
- A virtual `Quote` container type for cart-level rules, with a relation to `SalesTransaction.SalesTransactionItem`.
- One `LineItem` type per bundle product, with relation ports mapped to the `ProductRelatedComponent` rows.
- `require(...)`, `exclude(...)` and `rule(..., "recommend", ...)` statements, each with a clear user message.
- `extern` variables only for context paths you have mapped (e.g. `SalesTransaction.OriginalActionType`).

A product maps to exactly **one** component type. Mapping it to both a LineItem and an AssetLineItem type is rejected. See RC-K4 for syntax and rule selection.

### Step 3: Import and validate
1. Create the `ExpressionSet` (`UsageType = Constraint`) and its definition version, which must be **inactive**.
2. Write the CML to `ExpressionSetDefinitionVersion.ConstraintModel`.
3. Create the `ExpressionSetConstraintObj` rows that link CML types to products, classifications and components.
4. Writing the field doesn't validate the CML. Compile it by activating the version, which is the next step.

### Step 4: Activate (cycle) through the constraint-version resource
- Activate the version through the **constraint-version resource or the Constraint Builder buttons**, and check `success` in the response body.
- After any later CML change to an **active** version: deactivate, then reactivate, the same way. Confirm with the user (AskUserQuestion) before deactivating a version that quotes may be using.
- **Never toggle `ExpressionSetVersion.IsActive` by data update.** It skips compilation, and the solver can keep running the old model.

### Step 5: Prove it on a quote
Place a quote with the bundle (RC-11 or the UI) and configure it:
- **Require:** selecting X adds Y, or blocks the save with your message.
- **Exclude:** X and Z together are refused with your message.
- **Recommend:** the recommendation appears.
- **Cardinality:** exceeding the max is refused.

## Verify
Org read-back:
```bash
sf data query -o "$ORG" -q "SELECT Id, ApiName FROM ExpressionSet WHERE ApiName = '<MODEL_API_NAME>'"
sf data query -o "$ORG" -q "SELECT COUNT() FROM ExpressionSetConstraintObj WHERE ExpressionSet.ApiName = '<MODEL_API_NAME>'"
sf data query -o "$ORG" -q "SELECT Id, Product2.Name, Quantity, ParentQuoteLineItemId FROM QuoteLineItem WHERE QuoteId = '<TEST_QUOTE_ID>'"
```
Expect one constraint-object row per mapped type, and the test quote's lines to match each rule's expected outcome. **Amendment check (with RC-63/64):** amend the sold bundle's quantity and read back attributes as well as prices. A missing configurator node status can reset answers to their CML defaults.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first: this deactivates and deletes catalog and constraint data. Count rows with a SELECT before each delete, and only touch records this run created.
1. Deactivate the constraint version through the constraint-version resource or the Constraint Builder buttons (not a data update of `IsActive`).
2. Delete the `ExpressionSetConstraintObj` rows, then the definition version and the `ExpressionSet`.
3. Delete the test quote. Then remove `ProductRelatedComponent`, `ProductComponentGroup` and the bundle root `Product2` (a product already used on a quote, order or asset can't be deleted: set `IsActive = false` instead).
4. Re-run the Verify queries: they should return no rows.

## Troubleshooting and background
Moving a model to another org, open items and the source note are in [reference.md](reference.md).
