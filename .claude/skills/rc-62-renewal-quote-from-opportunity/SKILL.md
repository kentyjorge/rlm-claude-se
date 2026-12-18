---
name: rc-62-renewal-quote-from-opportunity
description: "Use when adding a Renewal Quote button on Opportunity that builds a renewal quote from the account's renewable assets. Not for amendments (RC-64)."
---

# RLM "Renewal Quote" Opportunity Action

## Overview
Adds a **Renewal Quote** button to the Opportunity record page in a Revenue Cloud (RLM) org. In one guided run it:

1. Reads the opportunity, its account and its opportunity products, and builds the list of product IDs once.
2. Finds the account's **renewable assets** in a single query. An asset qualifies when it:
   - is on one of the opportunity's products;
   - is lifecycle-managed (`HasLifecycleManagement = true`);
   - has both `RenewalTerm` and `RenewalTermUnit` set;
   - has a `LifecycleEndDate` that hasn't passed (expired and fully cancelled assets are left out).
3. **Skips bundle children.** It looks up only the `AssetRelationship` records (AssetRole = Bundle) for those candidate assets, because renewing the bundle parent renews its children.
4. Shows a **confirmation screen**:
   - the assets in a table, **all ticked by default**, so the rep can untick any;
   - a **warning if the opportunity already has quotes**, to avoid accidental duplicates.

   If nothing qualifies, it shows a "No Renewable Assets" screen instead.
5. Calls the standard Revenue Cloud invocable action **`initiateRenewal`** with **only the ticked assets** (`renewOutputType` = `Quote`). This creates the renewal quote and its lines.
6. Links the new quote to the opportunity (`Quote.OpportunityId`, `Quote.QuoteAccountId`).
7. Shows a **success screen** with a link to the quote. If anything fails, an **error screen** shows the platform message. If the quote was created but couldn't be linked, the error screen still links to the quote.

The button appears only on opportunities whose **Type is not "New Business"** (renewal and existing-business opportunities).

No Apex and no custom fields are involved: just one quick action and one screen flow. An optional second flow keeps asset renewal terms populated.

## Prerequisites

### Required Connections
- A Salesforce org connection with Revenue Cloud (Revenue Lifecycle Management) enabled.

### Other Requirements
- **Renewals enabled** in Revenue Cloud, so the `initiateRenewal` action is available. Check: Setup › Flows › new Autolaunched flow › Action › search "Initiate Renewal".
- **Assets created from orders** (`HasLifecycleManagement = true`) on term-based product selling models, with a `LifecycleEndDate`. Evergreen assets with no end date are not offered.
- **`RenewalTerm` and `RenewalTermUnit` populated** on the assets to renew, including bundle children and one-time items that the platform pulls into the same request. Use the optional flow and the backfill in Step 4.
- The opportunity has **opportunity products** for the products being renewed.
- A Lightning **Opportunity record page** that uses Dynamic Actions (a highlights panel with an `actionNames` list), or a page layout.
- API version 62.0 or later. The flow is saved at API 66.0; lower `apiVersion` in the flow file if your org is older.

### Placeholders
| Placeholder | Meaning |
|---|---|
| `{{OPP_FLEXIPAGE}}` | DeveloperName of the Opportunity record page (for example `RLM_Opportunity_Record_Page`) |
| `{{DEMO_ACCOUNT_ID}}` | Account used for the backfill and test |
| `{{OPP_ID}}` | Renewal opportunity used for testing |

## Files in this recipe
| File | Purpose |
|---|---|
| `Opportunity.Renewal_Quote.quickAction-meta.xml` | Flow quick action "Renewal Quote" → `RLM_Create_Renewal_Quote_from_Opp` |
| `RLM_Create_Renewal_Quote_from_Opp.flow-meta.xml` | Screen flow (Active, v2) that selects assets and calls `initiateRenewal` |
| `RLM_Asset_Default_Renewal_Term.flow-meta.xml` | **Optional.** Before-save Asset flow: sets `RenewalTerm = 1`, `RenewalTermUnit = Annual` on lifecycle-managed assets when either is blank. Only fills blanks. |
| `flexipage-action-snippet.xml` | Dynamic Actions entry that adds the button to the Opportunity page (hidden on New Business) |
| `gen_flow.py` | Python generator for the screen flow (rename to `.py`). Edit it to change screen text, filters or columns, then regenerate. |
| `package.xml`, `sfdx-project.json` | Deploy manifest and project file |

## How the flow works

| Step | Element | Notes |
|---|---|---|
| 1 | Get Opportunity → Get Opportunity Products → Loop Opp Products | Builds `col_ProductIds` (one loop) |
| 2 | Check Has Products | No products → No Renewable Assets screen |
| 3 | **Get Candidate Assets** | Account = opp account; Product2Id **In** `col_ProductIds`; HasLifecycleManagement = true; RenewalTerm and RenewalTermUnit not null; LifecycleEndDate ≥ now |
| 4 | Loop Candidate Ids → **Get Bundle Children** | AssetRelationship where RelatedAssetId **In** candidates and AssetRole = Bundle (account-scoped, not org-wide) |
| 5 | Loop Bundle Children → Loop Filter Candidates | Builds a `;`-separated child ID string, then one pass drops children |
| 6 | Get Asset Details, Get Existing Quotes, Count Existing Quotes | Table data and duplicate warning count |
| 7 | Screen Confirm | Data table: multi-select, all rows pre-selected, at least 1 row required; warning shown when the opportunity already has quotes |
| 8 | Loop Selected Assets → Initiate Renewal Action | Renews **only the ticked rows**. Fault → error screen. |
| 8b | **Get Renewal Quote** (v2.1) | Reads the new quote's StartDate |
| 9 | Link Quote to Opportunity | Sets OpportunityId, QuoteAccountId and **Name = `fx_Renewal_Quote_Name`** ("<Opportunity> - Renewal <start date>", max 255). Fault → error screen that still links to the quote. |

All loops are single-level (no nested loops), so cost grows linearly with the number of assets.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-flight checks
```bash
# Names free / existing versions
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName IN ('RLM_Create_Renewal_Quote_from_Opp','RLM_Asset_Default_Renewal_Term')"
sf org list metadata --target-org "$ORG" --metadata-type QuickAction | grep -i "Opportunity.Renewal_Quote"

# Assets that would be skipped or would break a renewal (blank term or unit)
sf data query --target-org "$ORG" -q "SELECT Id, Name, AccountId, RenewalTerm, RenewalTermUnit, LifecycleEndDate FROM Asset WHERE HasLifecycleManagement = true AND (RenewalTerm = null OR RenewalTermUnit = null)"

# Opportunity record page in use
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName FROM FlexiPage WHERE EntityDefinitionId = 'Opportunity'"
```
If a flow or action with the same name exists, confirm with the user (AskUserQuestion) before overwriting it, and back it up (`sf project retrieve start --metadata ...`) before deploying.

### Step 2: Set up the project
```bash
mkdir -p renewal-quote/force-app/main/default/{flows,quickActions} && cd renewal-quote
cp <recipe>/sfdx-project.json <recipe>/package.xml .
cp <recipe>/RLM_Create_Renewal_Quote_from_Opp.flow-meta.xml force-app/main/default/flows/
cp <recipe>/Opportunity.Renewal_Quote.quickAction-meta.xml force-app/main/default/quickActions/
# Optional renewal-term default:
cp <recipe>/RLM_Asset_Default_Renewal_Term.flow-meta.xml force-app/main/default/flows/
```
If you leave out the optional flow, remove its `<members>` line from `package.xml`.

### Step 3: Check, then deploy
```bash
sf project deploy start --dry-run --target-org "$ORG" --manifest package.xml --test-level NoTestRun   # check only, no changes
sf project deploy start           --target-org "$ORG" --manifest package.xml --test-level NoTestRun
```
Both flows deploy as **Active**; deploying over an existing flow creates a new active version. In production, the org's flow test-coverage setting may require `--test-level RunLocalTests`.

### Step 4: Backfill renewal terms on existing assets
The optional flow only fires on asset create or update, so existing assets need a one-time backfill. Set the term **in the unit of the asset's selling model**; the platform multiplies `RenewalTerm` by the selling model's pricing term.

| Selling model | Set |
|---|---|
| Term Annual (pricing term unit Annual) | `RenewalTerm = 1`, `RenewalTermUnit = 'Annual'` |
| Term Monthly (pricing term unit Months) | `RenewalTerm = 12`, `RenewalTermUnit = 'Months'` |

```apex
// Back up first: query Id, RenewalTerm, RenewalTermUnit for these assets.
List<Asset> fix = [SELECT Id FROM Asset WHERE HasLifecycleManagement = true
                   AND AccountId = '{{DEMO_ACCOUNT_ID}}'
                   AND (RenewalTerm = null OR RenewalTermUnit = null)];
for (Asset a : fix) { a.RenewalTerm = 1; a.RenewalTermUnit = 'Annual'; }
update fix;
```
Run it with `sf apex run --target-org "$ORG" --file backfill.apex`. Valid `RenewalTermUnit` values are Months, Quarterly, Semi-Annual, Weekly and Annual.

### Step 5: Add the button to the Opportunity record page
```bash
sf project retrieve start --target-org "$ORG" --metadata FlexiPage:{{OPP_FLEXIPAGE}}
```
In `force-app/main/default/flexipages/{{OPP_FLEXIPAGE}}.flexipage-meta.xml`, find the highlights-panel component's `<name>actionNames</name>` `<valueList>`. Paste the `<valueListItems>` block from `flexipage-action-snippet.xml` where you want the button, then deploy:
```bash
sf project deploy start --target-org "$ORG" --source-dir force-app/main/default/flexipages/{{OPP_FLEXIPAGE}}.flexipage-meta.xml
```
If the page doesn't use Dynamic Actions, add **Renewal Quote** to the Opportunity page layout instead (Mobile & Lightning Actions section), or open the page in Lightning App Builder and choose Upgrade Now on the highlights panel.

Confirm with the user (AskUserQuestion) before deploying over the existing page. Retrieve the page fresh right before editing. Deploying a stale copy overwrites other people's changes.

## Verify
1. **Dry run (no data created).** This anonymous Apex mirrors the flow's selection for one opportunity:
   ```apex
   Id oppId = '{{OPP_ID}}';
   Opportunity o = [SELECT AccountId FROM Opportunity WHERE Id = :oppId];
   Set<Id> prods = new Set<Id>();
   for (OpportunityLineItem l : [SELECT Product2Id FROM OpportunityLineItem WHERE OpportunityId = :oppId]) prods.add(l.Product2Id);
   Map<Id, Asset> cands = new Map<Id, Asset>([SELECT Id, Name, RenewalTerm, RenewalTermUnit FROM Asset
       WHERE AccountId = :o.AccountId AND Product2Id IN :prods AND HasLifecycleManagement = true
       AND RenewalTerm != null AND RenewalTermUnit != null AND LifecycleEndDate >= :Datetime.now()]);
   Set<Id> children = new Set<Id>();
   for (AssetRelationship r : [SELECT RelatedAssetId FROM AssetRelationship WHERE AssetRole = 'Bundle' AND RelatedAssetId IN :cands.keySet()]) children.add(r.RelatedAssetId);
   for (Asset a : cands.values()) if (!children.contains(a.Id)) System.debug('WOULD OFFER: ' + a.Name + ' ' + a.RenewalTerm + ' ' + a.RenewalTermUnit);
   ```
2. **In the UI:** open a non-New-Business opportunity that has products and click **Renewal Quote**. The table lists the assets with every row ticked. If the opportunity already has quotes, an orange warning appears. Untick one asset and click **Next**; the success screen links to the new quote.
3. **Check the quote:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Id, Name, OpportunityId, QuoteAccountId, (SELECT Product2.Name, StartDate, EndDate, QuoteAction.Type FROM QuoteLineItems) FROM Quote WHERE OpportunityId = '{{OPP_ID}}' ORDER BY CreatedDate DESC LIMIT 1"
   ```
   Expected:
   - `OpportunityId` and `QuoteAccountId` are set, and `Name` = "<Opportunity> - Renewal <yyyy-mm-dd>" (v2.1).
   - The quote starts the day after the old contract end; `RLM_TermMonths__c` / `RLM_EndDate__c` stay blank (the lines carry the dates). RC-60 v4 derives the contract term from the lines and always creates a **new** contract for it.
   - Lines have QuoteAction Type `Renew`.
   - The unticked asset is absent.
   - Bundle children appear under their renewed bundle parent.
   - Each line covers one renewal term after the asset's end date.

**Source-org test (11 Dec 2026):** 6 assets were offered with 4 bundle children excluded, and the duplicate warning showed because one quote already existed. With one asset unticked, the renewal quote had 9 Renew lines (5 ticked assets plus 4 bundle children through their parent). The unticked asset was absent, and the dates ran 2027-12-09 to 2028-12-08.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Not undoable: renewal term backfills on assets (Step 4) unless you kept the backup, and renewal quotes already created (ordinary quotes; delete only if the user agrees).
1. **Remove the button:** retrieve `{{OPP_FLEXIPAGE}}`, delete the `Opportunity.Renewal_Quote` valueListItem added in Step 5 (or remove it from the page layout), deploy at `$API_VERSION`.
2. **Back to v1 instead of removing:** in Setup > Flows > RLM Create Renewal Quote from Opp > View Versions, activate version 1, or redeploy the backup taken in Step 1.
3. **Remove completely:** deactivate the flows (Setup > Flows, or redeploy with `<status>Obsolete</status>`), then `sf project delete source -m "Flow:RLM_Create_Renewal_Quote_from_Opp" -m "QuickAction:Opportunity.Renewal_Quote" -o "$ORG"`, adding `-m "Flow:RLM_Asset_Default_Renewal_Term"` if the optional flow was deployed.
4. Verify neither flow remains in `FlowDefinition` and the Opportunity page no longer shows the button.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
