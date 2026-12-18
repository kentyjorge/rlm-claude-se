---
name: rc-31-ramp-lines-builder
description: "Use when reps need a Ramp Lines button on the quote to build multi-year ramp segments (yearly or custom, uplift/discount). Not for static single-term quotes."
---

# RLM Ramp Lines: Multi-Year Ramp Builder on the Quote

## Overview
This recipe adds a **Ramp Lines** button to Revenue Cloud (RLM) quotes. The rep opens it, picks a segment type (Yearly or Custom), defines the segments (start/end dates, optional uplift % and discount, name), and applies the ramp. The builder then:
1. puts the quote's lines into a first ramp segment group,
2. clones that group into the other segments through the Revenue Cloud sales-transaction APIs,
3. aligns each segment's dates, writes each segment's uplift onto its group, and reprices,
4. sets the quote term (`RLM_TermMonths__c`) and the quote end date (`RLM_EndDate__c`) from the segments.

The result is one quote that carries a multi-year ramp (for example Year 1 / Year 2 / Year 3 with a yearly uplift) instead of several opportunities.

Tested in a Revenue Cloud demo org (customer demo, Dec 2026) on a 3-year ramp. The files in this recipe are the **hardened** version from that run; see "Fixes applied".

| Component | File(s) | Role |
|---|---|---|
| Quote action | `Quote.Ramp_Lines.quickAction-meta.xml` | "Ramp Lines" button (Flow action) |
| Screen flow | `Launch_Create_Ramps.flow-meta.xml` | One screen (`CreateGroupRamps`) hosting `c:quoteRampBuilder`; passes `recordId` |
| LWC | `quoteRampBuilder.{js,html,css,js-meta.xml}` | Segment editor; targets FlowScreen and RecordPage. Calls `QuoteRampController.getQuoteRampContext` (cacheable) and `applyGroupRamp` |
| Apex | `QuoteRampController.cls` (+meta) | Builds the ramp. Public methods: `getQuoteRampContext(Id quoteId)`, `applyGroupRamp(Id quoteId, String segmentsJson, String additionalSegmentLinesJson)`, `addProductToRampSegments(...)` |
| Apex test | `QuoteRampControllerTest.cls` (+meta) | 15 unit tests with an HTTP callout mock |
| Apex test | `QuoteRampControllerFlowTest.cls` (+meta) | **New in v2.1:** 8 end-to-end tests of `applyGroupRamp` and `addProductToRampSegments` (mocked Revenue Connect by URL, seeded ramped groups). Together: **84% coverage** of `QuoteRampController` (was 32%) |
| Apex helper | `RevConnectCallout.cls` (+meta) | POSTs to `callout:SelfOrgNC/services/data/v$API_VERSION/connect/rev/...` |
| Flow (optional, recommended) | `RLM_QuoteLine_Sync_Dates_From_Quote.flow-meta.xml` | After-save on QuoteLineItem: copies Quote StartDate / `RLM_EndDate__c` to **non-segment** lines; skips Evergreen and ramp-segment lines |
| Example | `ramp-spec.example.json` | Worked 3-year example with expected results |

Files are stored flat. Place them in SFDX folders as shown in Step 2.

## Prerequisites

### Required Connections
- Salesforce org  with **System Administrator** access: Revenue Cloud / Revenue Lifecycle Management with quote line groups and ramp segments (Transaction Line Editor "Create Ramp Schedule" available).

### Other Requirements
- **Self-org connection (required).** The builder calls the Revenue Cloud clone and place APIs as the running user through the named credential `SelfOrgNC`. Run the **RevCloud Self-Org OAuth Setup** recipe first (ConnectedApp `RevCloud`, AuthProvider `RevCloud`, ExternalCredential `SelfOrgOAuthEC`, NamedCredential `SelfOrgNC`, and a permission set that grants `SelfOrgOAuthEC-default`: the shipped `SelfOrg_OAuth_Callout_Access` or the org's own, see RC-10 Step 7), and authenticate the principal. Its test callout must print `STATUS=200`.
  - **Every user who runs Ramp Lines** needs that granting permission set (for example `SelfOrgAuth` in the source demo org).
- **Quote fields:**
  - `Quote.RLM_TermMonths__c` (Number 18,0): total ramp term in months.
  - `Quote.RLM_EndDate__c` (Date): the term end date. The standard `Quote.EndDate` is deliberately not used.
  - Create them if missing. The `RLM_EndDate__c` definition is in the RLM Renewals, Amendment Upsell & Quote Date Sync recipe.
- A priced Draft quote with 2+ subscription (term-defined) lines for testing.
- Use the the `sf-deploy` skill for deploy patterns, and browser automation (Claude in Chrome or the Playwright MCP) for the page step.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-check
```bash
sf data query -o "$ORG" --use-tooling-api -q "SELECT Name FROM ApexClass WHERE Name IN ('QuoteRampController','QuoteRampControllerTest','RevConnectCallout')"
sf data query -o "$ORG" --use-tooling-api -q "SELECT DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName IN ('Launch_Create_Ramps','RLM_QuoteLine_Sync_Dates_From_Quote')"
sf data query -o "$ORG" --use-tooling-api -q "SELECT DeveloperName FROM LightningComponentBundle WHERE DeveloperName = 'quoteRampBuilder'"
sf data query -o "$ORG" --use-tooling-api -q "SELECT DeveloperName FROM CustomField WHERE TableEnumOrId = 'Quote' AND DeveloperName IN ('RLM_TermMonths','RLM_EndDate')"
```
- If `RevConnectCallout` already exists (for example from another Revenue Cloud build), compare it with this file. If they're identical, skip it; if they differ, stop and ask.
- If `RLM_QuoteLine_Sync_Dates_From_Quote` already exists, compare versions. This copy **skips ramp-segment lines**. Keep the newer logic, and don't deploy over a customized version without asking.
- Confirm the self-org callout returns `STATUS=200`, using the OAuth recipe's test callout.

- **Check the ramp-schedule setting.** *Multiple Ramp Schedules Per Transaction* (`enableGroupRampMultiSchedulePref` in Revenue Management settings) decides how a group ramp is structured:
  - **ON:** two levels. One top-level `QuoteLineGroup` with `Type = 'RampScheduleGroup'` holds one segment subgroup per period, each pointing to it through `ParentQuoteLineGroupId`.
  - **OFF:** a single-level list of period groups.

  Neither EditGroup nor clone creates the parent schedule group. This controller creates it, so record the setting in `spec.orgTruth` and expect the two-level shape when it's ON. To check, retrieve `Settings:RevenueManagement` and read `enableGroupRampMultiSchedulePref`.

### Step 2: Lay out the project
```bash
P={{WORKDIR}}/ramp; mkdir -p $P/force-app/main/default/{classes,lwc/quoteRampBuilder,flows,quickActions}
printf '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"%s"}' "$API_VERSION" > $P/sfdx-project.json
D=$P/force-app/main/default
cp QuoteRampController.cls* QuoteRampControllerTest.cls* QuoteRampControllerFlowTest.cls* RevConnectCallout.cls* $D/classes/
cp quoteRampBuilder.js quoteRampBuilder.html quoteRampBuilder.css quoteRampBuilder.js-meta.xml $D/lwc/quoteRampBuilder/
cp Launch_Create_Ramps.flow-meta.xml RLM_QuoteLine_Sync_Dates_From_Quote.flow-meta.xml $D/flows/
cp Quote.Ramp_Lines.quickAction-meta.xml $D/quickActions/
```
The meta files use `<apiVersion>` 68.0 (66.0 for the action). If the org rejects 68.0, lower those values to the org's maximum.

### Step 3: Deploy Apex and LWC (dry run first)
```bash
cd {{WORKDIR}}/ramp
sf project deploy start -o "$ORG" -d force-app/main/default/classes -d force-app/main/default/lwc --test-level RunSpecifiedTests --tests QuoteRampControllerTest --tests QuoteRampControllerFlowTest --dry-run
sf project deploy start -o "$ORG" -d force-app/main/default/classes -d force-app/main/default/lwc --test-level RunSpecifiedTests --tests QuoteRampControllerTest --tests QuoteRampControllerFlowTest
```
Then run `QuoteRampControllerTest` and `QuoteRampControllerFlowTest` explicitly: expect 23 passing, `QuoteRampController` ≥ 75% (84%) and `RevConnectCallout` 91%. Deploy `RevConnectCallout` in the same pass as the controller.

### Step 4: Deploy flows and the quick action
```bash
sf project deploy start -o "$ORG" -d force-app/main/default/flows -d force-app/main/default/quickActions --test-level RunSpecifiedTests --tests QuoteRampControllerTest
```
Both flows deploy as Active. The date-sync flow is optional; skip its file if the org already has a newer one. If Step 1 found an existing flow or `RevConnectCallout` that would be overwritten, confirm with the user (AskUserQuestion) and back up the current version first.

### Step 5: Put the button on the Quote page
1. Find the active Quote Lightning page (for example `RLM_Quote_Record_Page`).
2. Retrieve that page fresh, and add `Quote.Ramp_Lines` to the highlights-panel action list (`<valueListItems><value>Quote.Ramp_Lines</value></valueListItems>`). Keep every existing button.
3. Deploying overwrites the existing page, so confirm with the user (AskUserQuestion) first. Deploy the page. If the page uses Dynamic Actions configured only in the UI, add the action through Lightning App Builder in the browser instead.

## Verify
1. On a Draft quote with 2+ subscription lines, open **Ramp Lines**. Choose **Yearly**, set 3 segments (for example 2026-12-01→2027-11-30, 2027-12-01→2028-11-30, 2028-12-01→2029-11-30), add uplift on Years 2 and 3 (for example 5% and 10%), and apply.
2. Check:
```bash
sf data query -o "$ORG" -q "SELECT Name, IsRamped, SegmentType, StartDate, EndDate, UnitPriceUplift FROM QuoteLineGroup WHERE QuoteId = '<QUOTE_ID>' ORDER BY SortOrder"
sf data query -o "$ORG" -q "SELECT QuoteLineGroup.Name, Product2.Name, Quantity, StartDate, EndDate, NetUnitPrice FROM QuoteLineItem WHERE QuoteId = '<QUOTE_ID>' ORDER BY QuoteLineGroup.SortOrder"
sf data query -o "$ORG" -q "SELECT RLM_TermMonths__c, RLM_EndDate__c, EndDate FROM Quote WHERE Id = '<QUOTE_ID>'"
```
Expected:
- 3 ramped segment groups, each with the selected lines and its own dates. Segment net unit prices reflect each segment's uplift on the **base** price.
- `RLM_TermMonths__c = 36`, `RLM_EndDate__c = 2029-11-30`, and the standard `EndDate` stays blank.
- **Worked example (the source demo org, Dec 14, 2026):** a ZZ-TEST USD quote built with the in-org Guided Quote: QB-API × 5, 2027-01-01 → 2029-12-31, USD 150,000. Ramped Yearly × 3 with Year 2 +5% and Year 3 +10%. Results:
  - toast "Ramp schedule was applied successfully";
  - 3 ramped groups (Year 1–3) with continuous dates, plus a **"Ramp Schedule" container** group;
  - net unit price **10,000 / 10,500 / 11,000** (each uplift applies to the Year 1 price; uplifts **don't compound**);
  - `RLM_TermMonths__c` 36, `RLM_EndDate__c` 2029-12-31, standard `EndDate` blank;
  - GrandTotal **USD 157,500**, pricing status CompletedWithPricing.
- Run the tests: `sf apex run test -o "$ORG" -n QuoteRampControllerTest -n QuoteRampControllerFlowTest -c -r human -w 10` → 23 pass, `QuoteRampController` ≥75% (84% in the source demo org, Dec 2026). Some trial orgs skip tests during deploy (0 tests run), so always run them yourself afterwards.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Ramps already applied to quotes (ramped groups, `RLM_TermMonths__c`, `RLM_EndDate__c`) are data and are not reverted by this; use a throwaway quote for tests. This recipe did not create `SelfOrgNC` or the OAuth objects (RC-10 owns them), so leave those.
1. **Remove the button:** retrieve the Quote Lightning page, delete the `<valueListItems><value>Quote.Ramp_Lines</value></valueListItems>` entry added in Step 5, deploy with `--api-version "$API_VERSION"`.
2. **Deactivate both flows** (`Launch_Create_Ramps`, and `RLM_QuoteLine_Sync_Dates_From_Quote` only if Step 1 showed it did not already exist): Setup → Flows, or redeploy with `<status>Obsolete</status>`. Active flows can't be deleted.
3. **Delete** what this recipe added: `sf project delete source -m "Flow:Launch_Create_Ramps" -m "QuickAction:Quote.Ramp_Lines" -m "LightningComponentBundle:quoteRampBuilder" -m "ApexClass:QuoteRampController" -m "ApexClass:QuoteRampControllerTest" -m "ApexClass:QuoteRampControllerFlowTest" -o "$ORG"`. Add `Flow:RLM_QuoteLine_Sync_Dates_From_Quote` and `ApexClass:RevConnectCallout` only if Step 1 showed they did not exist before (another build may use them).
4. If Step 1 found an existing version of either flow or `RevConnectCallout`, redeploy the backed-up version instead of deleting.
5. Verify the queries from Step 1 return no `QuoteRampController` / `quoteRampBuilder` rows and the Quote page no longer shows Ramp Lines. The `RLM_TermMonths__c` and `RLM_EndDate__c` fields are left in place.

## Fixes applied (Dec 2026 hardening; already in these files)

| Area | Before | After |
|---|---|---|
| Term (`RLM_TermMonths__c`) | 12-month segments counted as 11 (months between start and the inclusive end date) | Segment end dates are inclusive, so months are measured to **end + 1 day**: 3 × 12 = 36 (`totalTermMonths`) |
| Quote end date | Wrote the standard `Quote.EndDate` and left it at the Year 1 end | Writes **`RLM_EndDate__c` = the last segment's end**, and never `Quote.EndDate` (native repricing copies `EndDate` onto Evergreen lines) |
| Existing ramp schedule on the quote | Failed mid-way in Revenue Cloud: "You can't add line items to a ramp schedule group" | (a) When picking the segment-1 group, it skips ramp-schedule **container** groups (groups that other groups sit under). (b) `assertNoEmptyRampSegments` stops early with a clear message if empty ramped segments already exist |
| Uplift | Applied to the base price | Unchanged by design: each segment's uplift is relative to the base price and doesn't compound. `UnitPriceUplift` always mirrors the current input, including clearing it when left blank |

## How it works (apply sequence in `applyGroupRamp`)
1. Validate the input and quote access; parse the segments (`segmentType`, `startDate`, `endDate`, `uplift` → `QuoteLineGroup.UnitPriceUplift`, `discount` → `QuoteLineItem.Discount`, `name` → `QuoteLineGroup.Name`). Stop if empty ramped segments exist.
2. Move all lines into a segment-1 group (create or reuse a non-container group).
3. Make group 1 the first ramp segment (EditGroup through `connect/rev/sales-transaction/actions/place`).
4. Clone the additional segments (N-1) through `connect/rev/sales-transaction/actions/clone`.
5. Align the dates on all ramped groups.
6. Add the selected extra lines to segments 2…N (`additionalSegmentLinesJson`, a map of 1-based segment number → line ids, e.g. `{"2":["<lineId>"]}`).
7. Apply each segment's uplift and discount and propagate SegmentType to the line items.
8. Update the quote dates and term: `RLM_EndDate__c` = the last segment end, `RLM_TermMonths__c` = the summed inclusive months.

**Since v2.3 also:**
- **Guard.** `applyGroupRamp` (the button) refuses a quote that already has ramped groups, before changing anything. The message is: "This quote is already ramped (N segment(s)). Adjust segments, dates and products directly on the quote, or rebuild the ramp from the AI assistant."
- **Step 5b: one-time bundle components stay in segment 1.** One-time components whose bundle root is term-based, and their children, are removed from segments 2..N with one `DeleteProducts` call. Their names are kept in `lastRemovedOneTimeComponents`.
- **Errors.** All errors go through `rampError()`:
  - Aura/VF callers (the Ramp Lines screen) get an `AuraHandledException`;
  - invocable and MCP callers get `QuoteRampController.RampException` carrying the real message.
- **One-time lines never get an end date or period boundary** when they're added to a ramp (Step 6 and `addProductToRampSegments`).

## Rebuilding a ramp (`rebuildGroupRamp`, v2.3)
Used by the AI tool `rca_applyQuoteRamp` with `replaceExistingRamp: true` (RC-36). The screen doesn't offer it by design. Everything runs in one call:
1. Record the products that exist only in segments 2..N. They are dropped and listed back.
2. `DeleteSegment` for each later segment, **last first**. Each call sends the group **and all of its quote lines** with `method: DELETE`.
3. `ConvertToNonRampedGroup` on segment 1 (IsRamped false, SegmentType cleared).
4. Reset the segment 1 line dates:
   - term lines get the new segment 1 start and end;
   - one-time lines get the start date only, with the end cleared.
5. Run the internal apply with segment 1 as the forced base. Any segment 1 uplift is cleared.
6. Delete leftover empty non-ramped groups. This DML runs after all callouts.

Discounts on the segment 1 lines are kept. **Don't reprice between steps 4 and 5:** a reprice there prices Year 1 over the old term. Doing everything in one call avoids it. The ramp action rules are recorded in RC-K10.

All writes to quote lines go through the sales-transaction APIs, so the quote stays priced and never "Transaction Incomplete".

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
