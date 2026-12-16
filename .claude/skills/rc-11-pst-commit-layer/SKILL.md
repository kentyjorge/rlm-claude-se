---
name: rc-11-pst-commit-layer
description: "Use when custom Apex/LWC must write Revenue Cloud quotes or orders; deploys the Place Sales Transaction commit layer (bundle expansion, pricing). Not for read-only work."
---

# RLM Place Sales Transaction Commit Foundation (Quote + Order)

## Overview
Deploys a reusable Apex layer for writing Revenue Cloud (Revenue Lifecycle Management) Quotes and Orders **only** through Place Sales Transaction (PST). Bundles expand, the pricing procedure runs, and the header never shows "Transaction Incomplete". Every other recipe in this suite builds on it:

1. `.claude/skills/rc-32-custom-product-list`
2. `.claude/skills/rc-33-reconfigure-bundle-line`
3. `.claude/skills/rc-34-line-editor-row-actions`
4. `.claude/skills/rc-35-quote-group-workspace`

Use it whenever custom UI or Apex must add, update, reconfigure, or delete sales-transaction lines.

Placeholder convention: `<<NAME>>`. Replace every placeholder before running anything.

| Placeholder | Meaning |
|---|---|
| `<<PROJECT_DIR>>` | Local SFDX project root (API version 64.0+; built and verified on 68.0) |

## Prerequisites

### Required Connections
- Salesforce org (System Administrator) with Revenue Cloud / RLM enabled. It is the org in `$ORG`.

### Other Requirements
- Revenue Cloud features: Product Catalog Management, Salesforce Pricing (an active pricing procedure), Product Configurator, Transaction Management (Place Sales Transaction).
- The `RevSalesTrxn` Apex namespace must resolve in the org. If it doesn't, the first deploy fails with `Invalid type: RevSalesTrxn.*`, and RLM isn't provisioned.
- Quote and Order objects with Quote Line Groups enabled (`QuoteLineGroup`), and the standard price book active.
- Read the docs on Revenue Cloud before you start. Use the metadata deploy capability for deployments.

## Files in this recipe
```
force-app/main/default/classes/
  RLM_SalesTransactionHeader.cls (+meta)       Quote-or-Order abstraction + per-object schema map
  RLM_SalesTransactionGraphBuilder.cls (+meta) Builds PST record graphs (add / configured / reconfigured)
  RLM_PlaceSalesTransaction.cls (+meta)        PST executor wrapper + commit modes + graph helpers
  RLM_PlpTestData.cls (+meta)                  Shared test data (Account, Quote, Order, Product, PSM, PBE)
```
No placeholders inside these files. Copy them verbatim.

> **File layout.** Reference files are stored flat (no folders). Recreate the structure shown under "Files in this recipe": every `.cls` and `.cls-meta.xml` goes in `force-app/main/default/classes/`.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Check for name collisions
```bash
cd <<PROJECT_DIR>>
sf data query --target-org "$ORG" --use-tooling-api \
  --query "SELECT Name FROM ApexClass WHERE Name LIKE 'RLM\_%'" --json
```
If any of the four class names already exist, stop. Ask the user whether to overwrite them or rename them with a different prefix (use AskUserQuestion; Step 3 overwrites same-named classes). Renaming must be consistent across every recipe in the suite.

### Step 2: Copy the classes into the project
Copy `force-app/main/default/classes/*` from this recipe into `<<PROJECT_DIR>>/force-app/main/default/classes/`. Set `<apiVersion>` in each `-meta.xml` to the project's `sourceApiVersion` if it is lower than 68.0 and the deploy complains.

### Step 3: Deploy
```bash
sf project deploy start --target-org "$ORG" --wait 20 \
  --metadata ApexClass:RLM_SalesTransactionHeader ApexClass:RLM_SalesTransactionGraphBuilder \
             ApexClass:RLM_PlaceSalesTransaction ApexClass:RLM_PlpTestData
```
Test coverage for these classes comes from the tests in `.claude/skills/rc-32-custom-product-list` (`RLM_CustomPlpControllerTest`, `RLM_ConfiguratorLaunchServiceTest`). In production orgs, deploy recipe 2 in the same deployment so coverage is met.

### Step 4: Learn the API (used by every downstream recipe)
- `RLM_SalesTransactionHeader.load(recordId)` infers Quote or Order from the Id prefix. It reads the header WITH USER_MODE and exposes:
  - `pricebook2Id`, `currencyCode`, `accountId`, `defaultStartDate`
  - `isEditable` / `notEditableReason`: false while a calculation is in progress (QueuedForPricing, Saving, ConfigurationInProgress, and so on)
  - `schema`: line, group, attribute, and relationship object and field names
- `RLM_SalesTransactionGraphBuilder`:
  - `forAddLines(header, lines, groupTarget)`: header PATCH, ramp group PATCHes, and one line POST per line × segment. PBE, product, and selling model ids are revalidated server-side.
  - `forConfiguredTree(header, transactionContext, groupTarget)`: translates the Product Configurator's saved tree (synthetic `ref_` ids) into line, attribute, and relationship POSTs.
  - `forReconfiguredTree(header, transactionContext, rootLineId)`: diffs the saved tree against the persisted bundle:
    - PATCH quantity and attributes on kept lines
    - POST new components with their relationships
    - DELETE removed components (relationships first, then lines, deepest first)
    - never deletes the root
- `RLM_PlaceSalesTransaction`:
  - `commitWithExpansion(name, records)`: pricing FORCE + configuration FORCE. Pass a bundle root and PST expands its components.
  - `commitConfigured(name, records)`: pricing FORCE + configuration SKIP. Use it for configurator output, edits, and deletes.
  - `commitRampAdd(name, records)`: config FORCE + `GroupRampActionEnum.AddProducts`.
  - `revalidate(headerId)`: header-only reprice after direct DML; best-effort.
  - Helpers: `post`, `patch`, `del`, `referenceToken('refLine0')` → `@{refLine0.id}`, `describeGraph`.
  - Each method returns `Result{isSuccess, errorMessage, referenceIds, response}` and does not throw on PST errors.

Minimal call pattern (Apex):
```apex
RLM_SalesTransactionHeader h = RLM_SalesTransactionHeader.load(quoteId);
if (!h.isEditable) throw new AuraHandledException(h.notEditableReason);
List<RevSalesTrxn.RecordWithReferenceRequest> recs = new List<RevSalesTrxn.RecordWithReferenceRequest>{
    RLM_PlaceSalesTransaction.patch('refQuote', Quote.SObjectType, quoteId, new Map<String, Object>())
};
recs.add(RLM_PlaceSalesTransaction.del('refDelLine0', QuoteLineItem.SObjectType, lineId));
RLM_PlaceSalesTransaction.Result r = RLM_PlaceSalesTransaction.commitConfigured('MyGraph', recs);
if (!r.isSuccess) throw new AuraHandledException(r.errorMessage);
```

## Verify
- The deploy succeeds with 0 component errors.
- Run anonymous Apex against a real draft quote with at least one line. A header-only reprice must return `true`:
```bash
cat > /tmp/reval.apex <<'APEX'
Id q = [SELECT Id FROM Quote WHERE Status = 'Draft' ORDER BY LastModifiedDate DESC LIMIT 1].Id;
System.debug('REVAL ' + RLM_PlaceSalesTransaction.revalidate(q).isSuccess);
APEX
sf apex run --target-org "$ORG" --file /tmp/reval.apex | grep "REVAL"
```
- Full functional verification happens in recipes 2–5.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Build only deploys four Apex classes, so undo is a destructive deploy of those classes.
1. Check nothing else uses them (later recipes such as rc-32 reference `RLM_PlaceSalesTransaction` and `RLM_SalesTransactionHeader`): `sf data query --use-tooling-api -q "SELECT Name FROM ApexClass WHERE Body LIKE '%RLM_PlaceSalesTransaction%'" -o "$ORG"`. If dependants exist, delete them first or stop.
2. Delete the classes (dependants first, `RLM_PlpTestData` before the others if tests reference it): `sf project delete source -m ApexClass:RLM_PlpTestData -m ApexClass:RLM_PlaceSalesTransaction -m ApexClass:RLM_SalesTransactionGraphBuilder -m ApexClass:RLM_SalesTransactionHeader -o "$ORG"`.
3. If Step 1 found pre-existing classes you overwrote, redeploy your backup at `$API_VERSION`.
4. Verify the Step 1 query no longer lists the four names. Local copies in `force-app/` can be removed.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
