---
name: rc-33-reconfigure-bundle-line
description: "Use when an existing bundle root line on a quote must be reopened in the Product Configurator and saved with add/update/remove in one PST. Not for simple lines."
---

# RLM Reconfigure an Existing Bundle Line (Add / Update / Remove Components in One Save)

## Overview
Adds a **Configure** action to an existing bundle root line in any custom quote line editor.

The action reopens the org's Product Configurator on the persisted bundle. On Save & Exit, the saved tree is diffed against what's on the quote, and every change is committed in **one** Place Sales Transaction:
- changed quantities and attributes are PATCHed
- newly selected components are POSTed with their relationships and attributes
- deselected components are DELETEd (relationships first, then lines, deepest first)

The quote is then repriced. Cancel and no-change saves leave the quote untouched. Components render indented under their parent bundle.

Placeholders use `<<NAME>>`:
- `$ORG`
- `<<PROJECT_DIR>>`
- `<<HOST_CONTROLLER>>`: your Apex controller behind the line editor
- `<<HOST_LWC>>`: your line-editor LWC
- `<<TEST_QUOTE_ID>>`
- `<<BUNDLE_PRODUCT>>`

## Prerequisites

### Required Connections
- Salesforce org (System Administrator) with Revenue Cloud / RLM.

### Other Requirements
- Recipe `.claude/skills/rc-11-pst-commit-layer` deployed. It provides `RLM_SalesTransactionGraphBuilder.forReconfiguredTree` and `RLM_PlaceSalesTransaction.commitConfigured`.
- Recipe `.claude/skills/rc-32-custom-product-list` deployed. It provides `RLM_ConfiguratorLaunchService.buildReconfigureLaunch` and the LWC `rlmConfiguratorModal`.
- A host line editor: an LWC on the Quote record page plus an Apex controller that returns the quote's lines. If you have none, use `.claude/skills/rc-35-quote-group-workspace`, which already contains everything in this recipe.
- A quote containing a `<<BUNDLE_PRODUCT>>` root line (`Type='Bundle'`, `ConfigureDuringSale='Allowed'`) with at least one optional component in its product structure.

## Files in this recipe
- `snippets.md`: exact Apex and LWC code to paste into the host, extracted from the working build:
  - `getReconfigureLaunch`, `commitReconfigured`
  - line-row building with `isComponent` / `isConfigurable` and bundle ordering
  - `quotePatch` / `placeWithPricing` helpers
  - LWC `configureLine`, `applyWorkspace` header refresh

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Add the Apex endpoints to the host controller
From `snippets.md`, paste **"Apex: launch + commit"** into `<<HOST_CONTROLLER>>`:
- Replace `Workspace` / `loadWorkspace(quoteId)` with the host's refreshed-payload type and loader.
- Keep the `header.isEditable` guard.
- Keep the early return when `built.lineCount == 0`. It means no change, so no PST call is made.
- Remove the `System.debug(... context = ...)` line in production. It logs the whole configurator payload.

If the host lacks `requireQuote` / `handled`, add them:
```apex
private static Quote requireQuote(Id quoteId) {
    List<Quote> q = [SELECT Id FROM Quote WHERE Id = :quoteId WITH USER_MODE LIMIT 1];
    if (q.isEmpty()) throw handled('Quote not found.');
    return q[0];
}
private static AuraHandledException handled(String message) {
    AuraHandledException ex = new AuraHandledException(message);
    ex.setMessage(message);
    return ex;
}
```

### Step 2: Expose isComponent / isConfigurable on each line row
Paste **"Apex: line rows ..."** (or merge into the existing line query). Required pieces:
- query `QuoteLineRelationship (MainQuoteLineId, AssociatedQuoteLineId)` for the quote
- `isComponent` = the line appears as `AssociatedQuoteLineId`
- `isConfigurable` = `!isComponent && Product2.Type == 'Bundle' && Product2.ConfigureDuringSale == 'Allowed'`
- `bundleOrdered(...)`, so each bundle's components follow their root

Remove `CurrencyIsoCode` if the org is single-currency.

### Step 3: Add the LWC handler
In `<<HOST_LWC>>`, add the imports and `configureLine(lineId)` from `snippets.md`. Wire it to a per-row Configure button shown when `line.isConfigurable` is true, or use the dropdown from `.claude/skills/rc-34-line-editor-row-actions`.

The modal must be opened with `size: 'full'`. Commit only when `result.status === 'finished' && result.transactionContext`. Wrap everything in an `isSaving` guard.

Indent component rows (`line.isComponent`) in the product cell, for example `padding-left: 1.5rem`.

### Step 4: Refresh the record header after commit
In the host's apply-payload method, call the following after every successful write:
```js
notifyRecordUpdateAvailable([{ recordId: this.recordId }]).catch(() => {});
this.dispatchEvent(new RefreshEvent());
```
Without it, the Quote's Grand Total in the record highlights panel stays stale.

### Step 5: Deploy and test
This deploy overwrites `<<HOST_CONTROLLER>>` and `<<HOST_LWC>>` in the org. Retrieve and back them up first, and confirm with the user (AskUserQuestion) before deploying.
```bash
cd <<PROJECT_DIR>>
sf project deploy start --target-org "$ORG" --wait 20 \
  --metadata ApexClass:<<HOST_CONTROLLER>> LightningComponentBundle:<<HOST_LWC>>
sf apex run test --target-org "$ORG" --wait 20 --result-format human --class-names <<HOST_CONTROLLER>>Test
```
Add host tests:
- `getReconfigureLaunch` returns a `flowApiName` for a bundle root
- `commitReconfigured` with a context that equals the persisted tree performs no PST call
- malformed JSON throws "The configuration could not be read."

## Verify
Run in the browser on `<<TEST_QUOTE_ID>>`:
1. Only the `<<BUNDLE_PRODUCT>>` root shows Configure. Components and simple lines don't.
2. Configure → **add** an optional component → Save & Exit. A new indented component line appears, and totals reprice.
3. Configure → change a component **quantity** → Save. The quantity updates in place, with no new line.
4. Configure → **remove** the component added in check 2 → Save. The line and its relationship disappear.
5. Configure → **Cancel**, and Configure → Save with **no changes**. Both leave the line count and total unchanged.
6. The header Grand Total matches the lines after each save, and there's no Transaction Incomplete flag.
```bash
sf data query --target-org "$ORG" --query "SELECT COUNT() FROM QuoteLineRelationship WHERE MainQuoteLine.QuoteId='<<TEST_QUOTE_ID>>'"
```
Reset any test changes afterwards, for example quantities back to 1.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. This recipe creates no new metadata; it only adds code to the existing `<<HOST_CONTROLLER>>` and `<<HOST_LWC>>`, so undo means restoring them. Reconfigurations already committed to quotes (added or removed components, quantities) are data and are not reverted.
1. Restore the pre-change `<<HOST_CONTROLLER>>` (and its test class) and `<<HOST_LWC>>` from the backup taken before Step 5, or remove what Steps 1-4 added: `getReconfigureLaunch`, `commitReconfigured`, `requireQuote` / `handled` (only if you added them), the `isComponent` / `isConfigurable` row fields, `configureLine`, and the refresh calls.
2. Redeploy: `sf project deploy start -o "$ORG" --api-version "$API_VERSION" --metadata ApexClass:<<HOST_CONTROLLER>> LightningComponentBundle:<<HOST_LWC>>`.
3. Reset the test quote's lines (quantities back to 1, delete added components) as noted in Verify. Leave RC-11 and RC-32 in place.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
