---
name: rc-35-quote-group-workspace
description: "Use when the Quote page needs a custom workspace of line groups, linked records (sites/properties) and an inline line editor. Not for the stock line editor."
---

# RLM Quote Group Workspace (Groups, Linked Records, Line Editor)

## Overview
Deploys a complete custom quote workspace onto the Quote record page: a left pane of **Quote Line Groups** and a right pane line editor for the selected group.

Each group can be linked to any number of **Linked Records**, which are account-owned child records such as properties, sites, stores, locations, or facilities. That models the common "one quote, several delivery locations, different products per location" shape that stock Quote Line Groups alone don't cover.

The line editor supports inline editing of quantity, dates, and discount, a per-row Configure / Delete Line menu, Add Products into the selected group, and Recalculate. Every write goes through Place Sales Transaction, so the quote always reprices and never shows "Transaction Incomplete".

This is the capstone of the suite and bundles recipes 2, 3, and 4 into one deployable component.

Placeholders:

| Placeholder | Meaning |
|---|---|
| `<<PROJECT_DIR>>` | SFDX project root |
| `<<MY_DOMAIN_URL>>` | Org My Domain URL, e.g. `https://acme.my.salesforce.com` |
| `<<LINKED_OBJECT_LABEL>>` | Business name for the linked object, e.g. Property, Site, Store |
| `<<TEST_QUOTE_ID>>` | Draft quote with an Account |
| `<<ACCOUNT_ID>>` | Account on that quote |

**Rename decision, make it before Step 1.** This recipe ships generic names: object `Linked_Record__c`, junction `Group_Link__c`, Apex `QuoteGroupWorkspaceController`, LWC `quoteGroupWorkspace`. If the user wants domain names (`Property__c`, `Site__c`), do a consistent rename across every file before deploying, including the field, relationship names, and UI labels. Ask the user first; don't assume.

## Prerequisites

### Required Connections
- Salesforce org (System Administrator) with Revenue Cloud / RLM.

### Other Requirements
- **Recipe `.claude/skills/rc-11-pst-commit-layer` deployed.**
- **Recipe `.claude/skills/rc-32-custom-product-list` deployed**, including its org-side dependencies (`RLM_ProductDiscoveryService`, `RLM_ProductDiscoveryRequest`, `RLM_DiscoveryPbeService`, `rlmQuantityStepper`). Add Products and Configure need its flow and `rlmConfiguratorModal`.
- Quote Line Groups enabled on Quote.
- A Quote with an Account (via the Opportunity or `QuoteAccountId`) and an active price book, plus one bundle and one simple product in the catalog.
- Recipes 3 and 4 are already applied inside this controller and component. Don't apply them again.

## Files in this recipe
```
classes/QuoteGroupWorkspaceController.cls (+meta)       1196 lines. getWorkspace, createGroups, saveGroupLinkedRecords,
                                                        assignNewLines, deleteGroup, updateLines, recalc,
                                                        getDefaultCatalogId, getReconfigureLaunch, commitReconfigured, deleteLine
classes/QuoteGroupWorkspaceControllerTest.cls (+meta)   34 tests
classes/RLM_WorkspaceTestData.cls (+meta)               Test data (createAccount, createQuote, createLinkedRecords)
lwc/quoteGroupWorkspace/*                               Workspace component (HTML, JS, CSS, meta)
objects/Linked_Record__c/**                             Linked object + Account__c lookup
objects/Group_Link__c/**                                Junction: Quote_Id__c, Quote_Line_Group_Id__c,
                                                        Linked_Record__c, Link_Key__c (unique)
pages/RLM_SessionId.page (+meta)                        Session id for the default-catalog metadata read
permissionsets/Quote_Group_Workspace_User.permissionset-meta.xml
remoteSiteSettings/RLM_OrgDomain.remoteSite-meta.xml    Set url to <<MY_DOMAIN_URL>> before deploying
```

**Why the junction stores ids as Text:** `QuoteLineGroup` doesn't accept a custom lookup, so `Quote_Line_Group_Id__c` and `Quote_Id__c` are 18-character Text fields. `Link_Key__c` is unique (`groupId-recordId`) and prevents duplicate links at the database level. The controller cleans up orphaned links whose group no longer exists.

> **File layout.** Reference files are stored flat (no folders). Recreate the structure shown under "Files in this recipe": `.cls`/`.cls-meta.xml` → `classes/`, `quoteGroupWorkspace.*` → `lwc/quoteGroupWorkspace/`, `Linked_Record__c.object-meta.xml` → `objects/Linked_Record__c/` with `Account__c.field-meta.xml` in its `fields/` subfolder, `Group_Link__c.object-meta.xml` → `objects/Group_Link__c/` with its four `*.field-meta.xml` in `fields/`, `RLM_SessionId.page*` → `pages/`, the permission set → `permissionsets/`, the remote site → `remoteSiteSettings/`. All under `force-app/main/default/`.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Decide on names and check collisions
```bash
cd <<PROJECT_DIR>>
sf data query --target-org "$ORG" --use-tooling-api --json \
  --query "SELECT QualifiedApiName FROM EntityDefinition WHERE QualifiedApiName IN ('Linked_Record__c','Group_Link__c')"
sf data query --target-org "$ORG" --use-tooling-api --json \
  --query "SELECT Name FROM ApexClass WHERE Name IN ('QuoteGroupWorkspaceController','RLM_WorkspaceTestData')"
```
If an object already serves the linked-record role (an existing `Property__c` or `Site__c`), do **not** create `Linked_Record__c`. Point the junction's lookup and the controller's queries at the existing object instead. It only needs a Name and an Account lookup.

### Step 2: Copy files and set the My Domain URL
Copy `force-app/main/default/**` from `${CLAUDE_SKILL_DIR}` into `<<PROJECT_DIR>>`, then:
```bash
sed -i 's|https://REPLACE-WITH-MY-DOMAIN.my.salesforce.com|<<MY_DOMAIN_URL>>|' \
  force-app/main/default/remoteSiteSettings/RLM_OrgDomain.remoteSite-meta.xml
sf org display --target-org "$ORG" --json   # confirm the instanceUrl matches
```
Set labels to the business term: edit `label` / `pluralLabel` in `objects/Linked_Record__c/Linked_Record__c.object-meta.xml` to `<<LINKED_OBJECT_LABEL>>`, and update the UI strings "Linked records" / "Edit linked records" in `lwc/quoteGroupWorkspace/quoteGroupWorkspace.html`.

### Step 3: Deploy objects, page, and remote site first
If Step 1 found any of these already in the org, confirm with the user (AskUserQuestion) before deploying over them.
```bash
sf project deploy start --target-org "$ORG" --wait 20 \
  --source-dir force-app/main/default/objects \
  --source-dir force-app/main/default/pages \
  --source-dir force-app/main/default/remoteSiteSettings
```

### Step 4: Deploy Apex and the component
```bash
sf project deploy start --target-org "$ORG" --wait 30 \
  --metadata ApexClass:QuoteGroupWorkspaceController ApexClass:QuoteGroupWorkspaceControllerTest \
             ApexClass:RLM_WorkspaceTestData LightningComponentBundle:quoteGroupWorkspace
```

### Step 5: Run the tests
```bash
sf apex run test --target-org "$ORG" --wait 20 --result-format human \
  --class-names QuoteGroupWorkspaceControllerTest
```
Expect 34 passing. Tests that exercise Place Sales Transaction depend on org configuration. If PST isn't available in the test context, assert the graph shape through the `@TestVisible` `deleteLineRecords` instead of asserting deleted rows.

### Step 6: Assign the permission set
```bash
sf project deploy start --target-org "$ORG" --wait 20 \
  --source-dir force-app/main/default/permissionsets
sf org assign permset --target-org "$ORG" --name Quote_Group_Workspace_User
```

### Step 7: Put the component on the Quote record page
Edit the Quote Lightning record page in the Lightning App Builder, drag **Quote Group Workspace** onto it (ideally a full-width tab), save, and activate. This replaces the active page assignment, so confirm with the user (AskUserQuestion) first and retrieve a backup of the page. The component is exposed for `lightning__RecordPage` on Quote only and reads `recordId` automatically.

### Step 8: Create sample linked records
```bash
sf data create record --target-org "$ORG" --sobject Linked_Record__c \
  --values "Name='North Site' Account__c=<<ACCOUNT_ID>>"
```
Only records whose `Account__c` matches the quote's account can be linked. That's enforced server-side.

## How the pieces fit
- `getWorkspace(quoteId)` returns the account, its linked records, the groups with their links and line counts, and all lines ordered with components indented under their bundle root.
- `createGroups(quoteId, names, linkedRecordIds)` creates one `QuoteLineGroup` per name and links the same records to each. `saveGroupLinkedRecords(groupId, linkedRecordIds)` replaces a group's links.
- **Add Products**: `getDefaultCatalogId()` reads `ProductDiscoverySettings.prodDiscDefaultCatalogOrgValue` through the Metadata SOAP API (the setting can hold an Id or a name, and null is returned gracefully), then the component hosts `RLM_DiscoverProductsCustom` in a modal. On FINISH, `assignNewLines(quoteId, groupId, existingLineIds)` moves every newly created line into the selected group.
- **Inline edits**: `updateLines(quoteId, linesJson)` sends a header PATCH plus one PATCH per edited line through PST, so the quote reprices.
- **Recalculate**: `recalc(quoteId)` is a header-only reprice.
- **Configure / Delete Line**: see recipes 3 and 4.
- After each successful write, the component calls `notifyRecordUpdateAvailable` and dispatches `RefreshEvent`, which keeps the Grand Total in the record header live.

## Verify
1. Tests pass (Step 5).
2. Open `<<TEST_QUOTE_ID>>`. The workspace renders with the account name and an empty group list.
3. Create two groups, linking different records to each. Confirm the junction rows:
```bash
sf data query --target-org "$ORG" --query "SELECT Quote_Line_Group_Id__c, Linked_Record__r.Name, Link_Key__c FROM Group_Link__c WHERE Quote_Id__c='<<TEST_QUOTE_ID>>'"
```
4. Select a group, click Add Products, add a simple product and a configured bundle. Both land in that group, with the bundle's components indented beneath it.
5. Inline-edit a quantity and a discount, then Save. Totals reprice and the header Grand Total updates immediately.
6. Use the row menu: Configure on the bundle, Delete Line on a throwaway line. Both behave as in recipes 3 and 4.
7. Click Recalculate. No errors, and no Transaction Incomplete flag.
8. Delete a group. Its lines and links go with it.
9. Try linking a record owned by a different account. It is rejected with "Choose linked records that belong to the quote account."
10. Clean up all test data afterwards.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Deleting the objects deletes every linked record and junction row, and group/line changes made through the workspace are data that is not reverted. Skip the object deletes if Step 1 pointed the junction at a pre-existing object.
1. **Remove the component** from the Quote record page in Lightning App Builder (or redeploy the backed-up page), save and activate.
2. **Unassign** `Quote_Group_Workspace_User` from users (Setup → Permission Set Assignments, or delete the `PermissionSetAssignment` rows), then delete the permission set.
3. **Delete test data:** `Group_Link__c` rows, then the sample `Linked_Record__c` rows from Step 8.
4. **Delete code and config:** `sf project delete source -m "LightningComponentBundle:quoteGroupWorkspace" -m "ApexClass:QuoteGroupWorkspaceController" -m "ApexClass:QuoteGroupWorkspaceControllerTest" -m "ApexClass:RLM_WorkspaceTestData" -m "ApexPage:RLM_SessionId" -m "RemoteSiteSetting:RLM_OrgDomain" -m "PermissionSet:Quote_Group_Workspace_User" -o "$ORG"`.
5. **Delete objects last,** `Group_Link__c` first, then `Linked_Record__c` (`-m "CustomObject:Group_Link__c" -m "CustomObject:Linked_Record__c"`); they go to the recycle bin and need erasing before the names can be reused. Use your renamed objects if you did the rename decision.
6. Leave RC-11 and RC-32 in place. Re-run the Step 1 queries to confirm the objects and classes are gone.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
