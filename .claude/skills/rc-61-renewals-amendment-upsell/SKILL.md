---
name: rc-61-renewals-amendment-upsell
description: "Use when adding renewal and amendment lifecycle automation: renewal quote from assets, net-new amendment products on the renewal opp, quote date sync. Requires base RLM_ renewal/contract flows."
---

# RLM Renewals, Amendment Upsell & Quote Date Sync

## Overview
Adds six pieces of Revenue Cloud (RLM) lifecycle automation to an org that already runs the base RLM_ renewal and contract flows:

1. **Renewal Quote from contract assets.** A "Renewal Quote" action on the renewal Opportunity creates a renewal quote from the account's renewable assets and links it to the Opportunity.
2. **Net-new amendment products on the renewal opp.** When an amendment order is activated, products the customer did not have before are added to the contract's renewal opportunity. The contract is also linked to that opportunity.
3. **Auto upsell opportunity.** When an amendment quote is created without an opportunity, an Upsell opportunity is created and linked to the quote.
4. **Quote line dates follow the quote.** Line StartDate/EndDate stay aligned to the quote header. Evergreen and ramp lines are excluded.
5. **Amendment quote end date from contract.** The quote term end date is filled from the Contract end date.
6. **Known fixes**, covered in Steps 5–7:
   - TotalPrice handling in the renewal-opportunity flow.
   - Asset RenewalTerm requirements.
   - Never writing the standard Quote.EndDate.

Use it when a demo needs the full "contract → amend → upsell → renew" story to work end to end.

The metadata files ship next to this file without folders. Step 2 rebuilds the project layout. Files named `RLM_CreateUpdateRenewalOpportunities.flow-meta.xml` and `SOURCE_*.flow-meta.xml` are reference copies only; do **not** deploy them.

## Prerequisites

### Required Connections
- Salesforce org (target org `$ORG`) with System Administrator access. Alias below: `$ORG`.

### Other Requirements
- **Revenue Cloud / Revenue Lifecycle Management enabled.** Assets are created from orders (`HasLifecycleManagement = true`), and the standard actions `initiateRenewal` / `initiateAmendment` are available.
- **Base RLM_ flows present**, especially `RLM_CreateUpdateRenewalOpportunities`, which creates the renewal opportunities from `CreateAssetOrderEvent`. Contract creation from orders must also be in place, with Order.ContractId populated.
- Amendments are created the standard way, so the amendment Quote has `OriginalActionType = 'Amend'` and `ContractId` set.
- A Standard price book. Renewal and upsell opportunities use the same price book as the quotes and orders.
- Valid Opportunity picklist values for the upsell opp: `{{UPSELL_STAGE}}` and `{{UPSELL_TYPE}}` (demo: `Add-On Business`). **Use an active open stage from the org**, e.g. the first one: `SELECT ApiName FROM OpportunityStage WHERE IsActive = true AND IsClosed = false ORDER BY SortOrder LIMIT 1`. Many orgs have no `Prospecting` (the flow file ships with it). RC-00 passes `spec.orgTruth.firstOpenStage`.
- Use the `sf-metadata` skill for deploy/retrieve patterns and `browser automation (Claude in Chrome or the Playwright MCP)` for any UI step.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-flight checks in the target org
Run these and stop to ask the user if anything collides.

```bash
# Existing flows with the same API names (would be overwritten)
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName IN ('RLM_Create_Renewal_Quote_from_Opp','RLM_Amendment_Order_Sync_Renewal_Opp_Products','RLM_Amendment_Quote_Create_Upsell_Opportunity','RLM_QuoteLine_Sync_Dates_From_Quote','RLM_Amendment_Quote_End_Date_From_Contract','RLM_CreateUpdateRenewalOpportunities')"

# Existing fields (Quote.RLM_EndDate__c often already exists in RLM demo orgs; reuse it)
sf sobject describe --sobject Quote --target-org "$ORG" --json | jq -r '.result.fields[] | select(.name=="RLM_EndDate__c") | .name+" "+.type'
sf sobject describe --sobject Contract --target-org "$ORG" --json | jq -r '.result.fields[] | select(.name=="Renewal_Opportunity__c") | .name+" "+.type'

# Other record-triggered flows on Quote / QuoteLineItem that already set dates (avoid two flows fighting over EndDate)
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT Definition.DeveloperName, ProcessType, Status FROM Flow WHERE Status='Active' AND ProcessType='AutoLaunchedFlow' AND (Definition.DeveloperName LIKE '%Quote%')"

# Picklist values for the upsell opportunity
sf sobject describe --sobject Opportunity --target-org "$ORG" --json | jq -r '.result.fields[] | select(.name=="StageName" or .name=="Type") | .name+": "+([.picklistValues[].value]|join(", "))'
```

Then do the following:
- **Existing `Quote.RLM_EndDate__c` of type Date:** keep it. Remove `objects/Quote/fields/RLM_EndDate__c.field-meta.xml` from the deploy, or deploy it (it only adds a description and the label "RLM End Date").
- **Another active flow already copies quote dates onto quote lines:** confirm with the user (AskUserQuestion) before deactivating it, or skip the `RLM_QuoteLine_Sync_Dates_From_Quote` flow. Two flows writing line EndDate cause save loops.
- **`{{UPSELL_STAGE}}` / `{{UPSELL_TYPE}}` differ from the demo values:** edit `RLM_Amendment_Quote_Create_Upsell_Opportunity.flow-meta.xml`. Replace the string values `Prospecting` (StageName) and `Add-On Business` (Type) in the `Create_Upsell_Opportunity` element.

### Step 2: Rebuild the project layout from the recipe files
Place each recipe file in the standard source-format layout. Set `R` to the folder holding the recipe's files (e.g. `.claude/skills/rc-61-renewals-amendment-upsell`).
```bash
P=~/rlm-lifecycle; R=.claude/skills/rc-61-renewals-amendment-upsell
mkdir -p $P/force-app/main/default/permissionsets $P/force-app/main/default/flows $P/force-app/main/default/quickActions $P/force-app/main/default/objects/Contract/fields $P/force-app/main/default/objects/Quote/fields $P/reference
cp $R/sfdx-project.json $R/package.xml $P/
for f in RLM_Create_Renewal_Quote_from_Opp RLM_Amendment_Order_Sync_Renewal_Opp_Products RLM_Amendment_Quote_Create_Upsell_Opportunity RLM_QuoteLine_Sync_Dates_From_Quote RLM_Amendment_Quote_End_Date_From_Contract; do cp $R/$f.flow-meta.xml $P/force-app/main/default/flows/; done
cp $R/Opportunity.Renewal_Quote.quickAction-meta.xml $P/force-app/main/default/quickActions/
cp $R/RLM_Lifecycle_Field_Access.permissionset-meta.xml $P/force-app/main/default/permissionsets/
cp $R/Renewal_Opportunity__c.field-meta.xml $P/force-app/main/default/objects/Contract/fields/
cp $R/RLM_EndDate__c.field-meta.xml $P/force-app/main/default/objects/Quote/fields/
cp $R/RLM_CreateUpdateRenewalOpportunities.flow-meta.xml $R/SOURCE_*.flow-meta.xml $P/reference/   # comparison only, never deploy
cd $P && find force-app -type f | sort   # expect 9 files
```
Run all later commands from `$P`.

### Step 3: Validate, then deploy fields → flows → quick action
```bash
sf project deploy start --dry-run --source-dir force-app --target-org "$ORG" --test-level NoTestRun
sf project deploy start --source-dir force-app/main/default/objects --target-org "$ORG"
sf project deploy start --source-dir force-app/main/default/flows --source-dir force-app/main/default/quickActions --target-org "$ORG"
sf project deploy start --source-dir force-app/main/default/permissionsets --target-org "$ORG"
sf org assign permset --name RLM_Lifecycle_Field_Access --target-org "$ORG"   # add --on-behalf-of for each demo user
```
All five flows deploy as **Active**. Field-level security ships as the permission set **`RLM_Lifecycle_Field_Access`** (Read/Edit on `Contract.Renewal_Opportunity__c` and `Quote.RLM_EndDate__c`). Assign it to every demo user; deploys don't grant field access on their own.

### Step 4: Add the "Renewal Quote" action to the Opportunity page
Flow-type quick actions **can** be added by metadata when the Opportunity record page uses Dynamic Actions: retrieve the FlexiPage fresh, add the action to the Highlights Panel `actionNames` list and redeploy (RC-60 and RC-62 do this; see the snippet below). Confirm with the user (AskUserQuestion) before deploying over the existing page. Otherwise, with `browser automation (Claude in Chrome or the Playwright MCP)`:
- **Lightning App Builder:** open the Opportunity record page, select the Highlights Panel, and add the action `Renewal Quote` under Dynamic Actions (upgrade the panel to Dynamic Actions first if needed). Save and activate. Confirm with the user (AskUserQuestion) before saving over an existing page.
- **Page layout:** Setup → Object Manager → Opportunity → Page Layouts → Mobile & Lightning Actions → drag `Renewal Quote` into the actions section.

If the Opportunity FlexiPage already uses Dynamic Actions (`actionNames` valueList in the FlexiPage XML), you may instead retrieve it, add `<valueListItems><value>Opportunity.Renewal_Quote</value></valueListItems>`, and redeploy.

### Step 5: Fix TotalPrice in the renewal-opportunity flow
The base `RLM_CreateUpdateRenewalOpportunities` flow is a clone of template `runtime_revenue_arcflows__RenewalOpp`. It fails to create or update renewal opportunity products when it sets **both** UnitPrice and TotalPrice on OpportunityLineItem. Salesforce allows only one.

```bash
sf project retrieve start --metadata Flow:RLM_CreateUpdateRenewalOpportunities --target-org "$ORG"
grep -n "TotalPrice" force-app/main/default/flows/RLM_CreateUpdateRenewalOpportunities.flow-meta.xml
```
Remove every `<assignmentItems>` and `<inputAssignments>` block that assigns `TotalPrice` on the OpportunityLineItem create/update variables. Keep UnitPrice and Quantity. Confirm with the user (AskUserQuestion) before redeploying, since this overwrites the org's existing flow; keep the retrieved copy as a backup. Then redeploy the flow. `reference/RLM_CreateUpdateRenewalOpportunities.flow-meta.xml` is the fixed source copy, for comparison only; do not deploy it over a different org's version.

### Step 6: Make sure every contract asset has a renewal term
Renewal fails with *"All assets in a request must have values for RenewalTermUnit and RenewalTerm"* if **any** asset in the request is blank. That includes bundle parents, bundle children and one-time hardware. The Renewal Quote flow also only picks up assets that have RenewalTerm set.

```bash
sf data query --target-org "$ORG" -q "SELECT Id, Name, AccountId, RenewalTerm, RenewalTermUnit FROM Asset WHERE HasLifecycleManagement = true AND (RenewalTerm = null OR RenewalTermUnit = null)"
```
Back up the result, then set the term on the demo contract's assets. Use one pricing term of the selling model, e.g. **1 / Annual** for Term Annual (renewal counts terms of the selling model, see RC-K9 and RC-62):
```apex
List<Asset> fix = [SELECT Id FROM Asset WHERE HasLifecycleManagement = true AND AccountId = '{{DEMO_ACCOUNT_ID}}' AND (RenewalTerm = null OR RenewalTermUnit = null)];
for (Asset a : fix) { a.RenewalTerm = 1; a.RenewalTermUnit = 'Annual'; }
update fix;
```
Run it with `sf apex run --file fix-renewal-term.apex --target-org "$ORG"`. Tell the user that new assets will keep arriving blank until the renewal term is set at the source (product / selling model / order line defaults).

### Step 7: Keep the standard Quote.EndDate empty
Native RLM repricing copies the standard header `Quote.EndDate` onto **Evergreen** lines, which then get an end date they should not have. The term end date belongs in `Quote.RLM_EndDate__c`. The two date flows read and write only that field.
- Check any custom quote-creation code (Apex, Place Sales Transaction payloads, flows) for writes to `Quote.EndDate`. Change them to `RLM_EndDate__c`.
- Clear the standard field on existing demo quotes (copy it to RLM_EndDate__c first if that is blank):
```apex
List<Quote> qs = [SELECT Id, EndDate, RLM_EndDate__c FROM Quote WHERE EndDate != null];
for (Quote q : qs) { if (q.RLM_EndDate__c == null) q.RLM_EndDate__c = q.EndDate; q.EndDate = null; }
update qs;
```

## How each flow behaves (for troubleshooting)
| Flow | Trigger | Logic |
|---|---|---|
| `RLM_Create_Renewal_Quote_from_Opp` | Screen flow from Opportunity action `Renewal_Quote` | Gets the account's assets with RenewalTerm set, keeps those whose Product2 is on the opp's OpportunityLineItems, and skips bundle children (via AssetRelationship, AssetRole = Bundle). Confirms on screen, then calls `initiateRenewal` (renewOutputType = Quote) and sets Quote.OpportunityId / QuoteAccountId. |
| `RLM_Amendment_Order_Sync_Renewal_Opp_Products` | Order after update, Status = Activated, ContractId not null, AsyncAfterCommit | Only runs when the order's Quote has OriginalActionType = Amend. Renewal opp = Contract.Renewal_Opportunity__c, or fallback: the account's open opp with CloseDate = Contract.EndDate, which is then stamped on the Contract. The opp must be open and on a matching price book. Adds order items with SellingModelType = TermDefined, Quantity > 0 and a product not already on the opp. |
| `RLM_Amendment_Quote_Create_Upsell_Opportunity` | Quote after create/update, OriginalActionType = Amend, OpportunityId null, AsyncAfterCommit | Creates the Opportunity "{Account} - Upsell - {CloseDate}" with CloseDate = today + 30, Stage/Type as configured and the quote's price book, then links it to the quote (only if the quote still has no opp). |
| `RLM_QuoteLine_Sync_Dates_From_Quote` | QuoteLineItem after create/update | EndDate := Quote.RLM_EndDate__c when it differs, RLM_EndDate__c is set, the line is not a ramp segment (SegmentIdentifier null), PricingTermCount > 0 and SellingModelType ≠ Evergreen. StartDate := Quote.StartDate under the same rules (Evergreen included). |
| `RLM_Amendment_Quote_End_Date_From_Contract` | Quote after create/update | For OriginalActionType = Amend with a ContractId and a blank RLM_EndDate__c, sets RLM_EndDate__c := Contract.EndDate. It never overwrites a value that is already set. |

## Verify
Run on a demo account with an activated contract and lifecycle-managed assets.

1. **Deployment:**
   ```bash
   sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName LIKE 'RLM_%' AND DeveloperName IN ('RLM_Create_Renewal_Quote_from_Opp','RLM_Amendment_Order_Sync_Renewal_Opp_Products','RLM_Amendment_Quote_Create_Upsell_Opportunity','RLM_QuoteLine_Sync_Dates_From_Quote','RLM_Amendment_Quote_End_Date_From_Contract')"
   ```
   Expect 5 rows, each with an ActiveVersionId.
2. **Upsell + end date:** create an amendment from the contract (standard Amend action). Within a minute, the amendment quote has OpportunityId set to a new opp "{Account} - Upsell - {date}" and RLM_EndDate__c = Contract.EndDate.
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Id, OriginalActionType, ContractId, RLM_EndDate__c, Opportunity.Name, Opportunity.StageName, Opportunity.Type FROM Quote WHERE OriginalActionType='Amend' ORDER BY CreatedDate DESC LIMIT 1"
   ```
3. **Line dates:** on that quote, add a term product and an Evergreen product. Term line EndDate = RLM_EndDate__c, Evergreen line EndDate stays blank, and both StartDates = Quote.StartDate.
4. **Net-new on renewal opp:** add a product the customer doesn't own to the amendment, then order and activate it. The contract's renewal opportunity gets a new OpportunityLineItem for that product, and `Contract.Renewal_Opportunity__c` is populated.
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Id, Renewal_Opportunity__c, Renewal_Opportunity__r.Name, (SELECT Product2.Name, Quantity FROM Renewal_Opportunity__r.OpportunityLineItems) FROM Contract WHERE Id='{{CONTRACT_ID}}'"
   ```
   If the subquery syntax is rejected, query the OpportunityLineItems by OpportunityId instead.
5. **Renewal quote:** open the renewal opportunity, click **Renewal Quote**, confirm, and check that a renewal quote is created and linked to the opp with the renewable assets as lines.
6. **No standard end date:** `SELECT COUNT() FROM Quote WHERE EndDate != null` returns 0 for quotes created after the change.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Reverse of Build. Not undoable: amendment orders already activated, upsell opportunities, and renewal quotes the flows created (ordinary records; delete only if the user agrees). Assets, `RenewalTerm` backfills (Step 6) and `Quote.EndDate` clears (Step 7) are not restored unless you kept the backup.
1. **Remove the button:** remove `Renewal Quote` from the Opportunity page or layout (Step 4); for a FlexiPage, retrieve it, delete the `Opportunity.Renewal_Quote` valueListItem, deploy at `$API_VERSION`.
2. **Deactivate the five flows** (Setup > Flows, or redeploy with `<status>Obsolete</status>`); active flows can't be deleted.
3. **Delete** the flows, quick action, fields and permission set from Step 3: `sf project delete source -m "Flow:RLM_Create_Renewal_Quote_from_Opp" -m "Flow:RLM_Amendment_Order_Sync_Renewal_Opp_Products" -m "Flow:RLM_Amendment_Quote_Create_Upsell_Opportunity" -m "Flow:RLM_QuoteLine_Sync_Dates_From_Quote" -m "Flow:RLM_Amendment_Quote_End_Date_From_Contract" -m "QuickAction:Opportunity.Renewal_Quote" -m "PermissionSet:RLM_Lifecycle_Field_Access" -o "$ORG"`. Leave `Quote.RLM_EndDate__c` if it pre-existed; `Contract.Renewal_Opportunity__c` can't be deleted while referenced by flows or data.
4. **Restore Step 5:** redeploy the backed-up `RLM_CreateUpdateRenewalOpportunities` retrieved before editing.
5. Re-run the Verify deployment query and expect 0 rows.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
