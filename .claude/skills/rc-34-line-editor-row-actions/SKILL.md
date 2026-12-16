---
name: rc-34-line-editor-row-actions
description: "Use when a custom quote line editor needs a row action menu (Configure, Delete Line) on top-level lines. Depends on RC-33 for Configure."
---

# RLM Quote Line Editor Row Actions (Configure + Delete Line)

## Overview
Adds a row action menu to a custom quote line editor, matching the pattern used by the pre-release Quote Workspace line editor.

A narrow first column holds a chevron button menu on every **top-level** line:
- **Configure**: bundle roots only. Reopens the Product Configurator (see `.claude/skills/rc-33-reconfigure-bundle-line`).
- **Delete Line**: any top-level line. Asks for confirmation, then deletes the line, all of its components, and their relationships in one Place Sales Transaction, and reprices the quote.

Component rows get **no** menu. They are removed with their parent or through Configure. Replacing an inline Configure link with this menu keeps the grid clean and gives every line a consistent home for actions.

Placeholders: `$ORG`, `<<PROJECT_DIR>>`, `<<HOST_CONTROLLER>>`, `<<HOST_LWC>>`, `<<TEST_QUOTE_ID>>`, `<<BUNDLE_PRODUCT>>`, `<<SIMPLE_PRODUCT>>`.

## Prerequisites

### Required Connections
- Salesforce org (System Administrator) with Revenue Cloud / RLM.

### Other Requirements
- Recipe `.claude/skills/rc-11-pst-commit-layer` deployed.
- Recipe `.claude/skills/rc-33-reconfigure-bundle-line` applied to the same host, if you want the Configure item. Delete Line works on its own.
- A host line editor (LWC + Apex controller) rendering lines in an HTML `<table>`, where each row has `line.id`, `line.isComponent`, and `line.isConfigurable`. `.claude/skills/rc-35-quote-group-workspace` ships one with all of this already in place.

## Files in this recipe
- `snippets.md`: `deleteLine` + `deleteLineRecords` Apex, the header and row HTML, the LWC imports and handlers, row decoration, and CSS. All extracted from the working build.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Add deleteLine to the host controller
Paste **"Apex: deleteLine + deleteLineRecords"** from `snippets.md` into `<<HOST_CONTROLLER>>`. It requires `quotePatch` and `placeWithPricing` (in the `.claude/skills/rc-33-reconfigure-bundle-line` snippets).

Guards, all required:
1. `requireQuote(quoteId)` and a null check on `lineId`
2. `header.isEditable` via `RLM_SalesTransactionHeader.load`
3. the line is on this quote (`SELECT COUNT() FROM QuoteLineItem WHERE Id = :lineId AND QuoteId = :quoteId`)
4. the line is **not** a component (`SELECT COUNT() FROM QuoteLineRelationship WHERE AssociatedQuoteLineId = :lineId` must be 0) → "Delete is only available for parent and standalone lines."

`deleteLineRecords` builds exactly one graph: the header PATCH, then DELETEs of every relationship touching the subtree, then DELETEs of the lines ordered deepest-first with the root last. The descendant walk is capped at depth 5 with a seen-set.

### Step 2: Add the actions column to the host HTML
From `snippets.md`:
- add the `<th scope="col" class="row-actions">` header cell as the **first** column
- add the `<td class="row-actions">` cell as the **first** cell of each line row
- increase every full-width `colspan` (group header rows, empty-state rows) by 1
- remove any inline Configure button from the product cell, keeping the indent markup for components

The menu uses `lightning-button-menu` with `icon-name="utility:down"`, `icon-size="x-small"`, `menu-alignment="left"`, `data-line={line.id}`, `onselect={handleRowAction}`, and `disabled={isSaving}`. Configure is wrapped in `lwc:if={line.isConfigurable}`; Delete Line is always present. The whole cell body is wrapped in `lwc:if={line.showActions}`.

### Step 3: Add the LWC JS
Add the imports, `handleRowAction`, `deleteLineWithConfirm`, and the `decorateLine` change (`showActions: !line.isComponent`) from `snippets.md`.

Behaviour that matters:
- bail out when `isSaving`
- when `hasPendingEdits`, set the error "Save or cancel your line edits first." and do nothing
- `LightningConfirm.open({label:'Delete Line', message:'Delete <name> and any options configured under it?', variant:'header', theme:'warning'})`
- on success, apply the refreshed payload, show a success toast, and clear that row from the dirty-rows map

### Step 4: Add the CSS
```css
.line-table th.row-actions,
.line-table td.row-actions { width: 2.5rem; padding-left: 2px; padding-right: 2px; }
```
Drop any now-unused `.configure-action` rule. Use the host table's class if it isn't `.line-table`.

### Step 5: Deploy and test
This deploy overwrites `<<HOST_CONTROLLER>>`, its test class and `<<HOST_LWC>>` in the org. Retrieve and back them up first, and confirm with the user (AskUserQuestion) before deploying.
```bash
cd <<PROJECT_DIR>>
sf project deploy start --target-org "$ORG" --wait 20 \
  --metadata ApexClass:<<HOST_CONTROLLER>> ApexClass:<<HOST_CONTROLLER>>Test \
             LightningComponentBundle:<<HOST_LWC>>
sf apex run test --target-org "$ORG" --wait 20 --result-format human --class-names <<HOST_CONTROLLER>>Test
```
Add these tests (the original build had 34 passing workspace tests after this change):
- `deleteLine_Throws_WhenLineIsComponent`
- `deleteLine_Throws_WhenLineIsNotOnQuote`
- `deleteLineRecords_BuildsHeaderRelationshipsThenLinesDeepestFirst`: it's `@TestVisible`, so assert graph shape without calling PST
- a standalone-line delete, where PST is available in the test context

## Verify
In the browser on `<<TEST_QUOTE_ID>>`:
1. Every top-level row shows a chevron in the first column; component rows show none.
2. On `<<BUNDLE_PRODUCT>>` the menu shows **Configure** and **Delete Line**; on `<<SIMPLE_PRODUCT>>` only **Delete Line**.
3. Configure still opens the configurator and saving still applies, which is the regression check for recipe 3.
4. Delete Line on a throwaway line: Cancel changes nothing; Confirm removes the line and totals reprice.
5. Delete Line on a bundle removes the root and every component in one step:
```bash
sf data query --target-org "$ORG" --query "SELECT COUNT() FROM QuoteLineItem WHERE QuoteId='<<TEST_QUOTE_ID>>'"
sf data query --target-org "$ORG" --query "SELECT COUNT() FROM QuoteLineRelationship WHERE MainQuoteLine.QuoteId='<<TEST_QUOTE_ID>>'"
```
6. No Transaction Incomplete flag after a delete. Test on throwaway lines, not demo data, and clean up afterwards.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. This recipe creates no new metadata; it only adds code to the existing host, so undo means restoring it. Lines already deleted through Delete Line cannot be restored; re-add them through Add Products or recreate the quote.
1. Restore the pre-change `<<HOST_CONTROLLER>>`, `<<HOST_CONTROLLER>>Test` and `<<HOST_LWC>>` from the backup taken before Step 5, or remove what Steps 1-4 added: `deleteLine` / `deleteLineRecords`, the first-column actions header and cell (and the `colspan` increases), `handleRowAction`, `deleteLineWithConfirm`, `showActions` in `decorateLine`, and the `.row-actions` CSS. Restore the inline Configure button if you removed it.
2. Redeploy: `sf project deploy start -o "$ORG" --api-version "$API_VERSION" --metadata ApexClass:<<HOST_CONTROLLER>> ApexClass:<<HOST_CONTROLLER>>Test LightningComponentBundle:<<HOST_LWC>>`.
3. Leave RC-11 and RC-33 in place; they are separate recipes.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
