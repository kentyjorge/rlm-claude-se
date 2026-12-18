---
name: rc-80-revenue-dashboards
description: "Use when deploying the three Revenue Cloud Lightning dashboards plus reports and the ARR calculation engine. Not for SKU insights (RC-81) or billing (RC-82)."
---

# RC-80 Analytics · Revenue Dashboards

> **Standard set:** part of the RC-00 Standard set. Owned by **A4**, Wave 3, **after the storyline**: once the storyline orders, renewals and amendments exist, run the recalculation (the tab's refresh button or the "Recalculate Revenue Insights" action), wait for the batch in Setup › Apex Jobs, then refresh the dashboard. Renumbered from "RC-70" (RC-70 stays the Admin Demo Call Guide). Not to be confused with **RC-81 ARR & SKU Insights** (`RI_` prefix), a lighter single-tab view; RC-80 owns the `Revenue_Insights` report folder and the `Revenue_Insights_Dashboards` dashboard folder.

## Overview
Deploys three Lightning reporting dashboards for a Revenue Cloud (Revenue Lifecycle Management) org. It adds the standard reports and a Salesforce dashboard behind them, the ARR calculation engine they read, and a small **Revenue Reporting** app that holds them all.

| Dashboard tab | Answers | Reads |
|---|---|---|
| **Revenue Insights** | Where ARR changed and on which deal: new logo, upsell, downsell, renewal uplift or decrease, churn. **Renewals count only the change.** Also new logo vs existing-customer growth, **year-by-year ACV for commissions** (list, discount impact, net annualized ACV, prorated booked, partial-year flag) and the ARR forecast by stage and quarter. | Asset Actions, Asset State Periods, Quote Lines, Opportunities |
| **ACV Insights** | Portfolio ACV by industry, account and stage: Total, Net New, New, Upsell, Renewed, Uplift and Churn ACV, plus TCV, services and one-time revenue. Also an ACV bridge, ACV by contract year and a renewal forecast. | Opportunity and Quote ARR fields (ARR engine), Assets, Orders |
| **Usage & Revenue** | MRR and ARR, active subscriptions, allowance utilization and resources over allowance, usage vs available by month, and the MRR trend. | Assets, Asset State Periods, Usage Summaries, Transaction Usage Entitlements |

Also included:
- 10 reports in the folder **Revenue Insights**;
- a 12-component dashboard **Revenue Insights**;
- 3 custom report types;
- a nightly classification job;
- a permission set.

Screenshots: `revenue-insights.png`, `revenue-insights-year-by-year.png`, `acv-insights.png`, `usage-revenue.png`, `dashboard.png`.

## Prerequisites

### Required Connections
- A Salesforce org connection with Revenue Cloud (Revenue Lifecycle Management) enabled.

### Other Requirements
- **Revenue Cloud objects** in use:
  - Asset, AssetAction, AssetActionSource, AssetStatePeriod
  - Order, OrderItem, OrderItemDetail
  - Quote, QuoteLineItem, QuoteAction
  - **Usage & Revenue tab only:** UsageSummary and TransactionUsageEntitlement (usage-based selling)
- Assets created from orders (`HasLifecycleManagement = true`), so asset actions and state periods exist.
- **Salesforce CLI** (`sf`) authenticated to the target org; Python 3 to unpack the bundle.
- API version 65.0 or later.
- **Recommended:** RC-61 and RC-62, the renewal and amendment recipes. Renewals and amendments create the asset actions that Revenue Insights classifies.

### Placeholders
| Placeholder | Meaning |
|---|---|
| `{{USERNAME}}` | User to receive the permission set |
| `REPLACE_WITH_RUNNING_USER@example.com` | Dashboard running user, inside the bundled dashboard file. `deploy.sh` replaces it automatically with the target org's user. |

## Files in this recipe
| File | Purpose |
|---|---|
| `revenue-dashboards-source.json` | **The complete deployable project** in one file: 142 source files (fields, Apex, LWC, flows, pages, tabs, app, permission set, report types, reports, dashboard, manifest, scripts and README). Includes a SHA-256 checksum. |
| `unpack.py` | Rebuilds the project folder from the bundle and checks the checksum. Shared with RC-82 (reads both bundle layouts). |
| `deploy.sh` | Copy of the deploy script inside the bundle, for reading. It deploys in dependency order, assigns the permission set, schedules the nightly job and runs the first recalculation. |
| `package.xml` | Manifest of the 105 components |
| `RRV_RevenueMovementService.cls` | Readable copy: nightly classification batch |
| `RRV_RevenueInsightsController.cls` | Readable copy: Revenue Insights tab controller |
| `UsageRevenueDashboardController.cls` | Readable copy: Usage & Revenue tab controller |
| `rrvRevenueInsights.js`, `rrvRevenueInsights.html` | Readable copy: Revenue Insights component |
| `rrvArrPortfolio.js` | Readable copy: ACV Insights component |
| `usageRevenueDashboard.js` | Readable copy: Usage & Revenue component |
| `RRV_Calculate_Quote_ARR.flow-meta.xml` | Readable copy: the core quote ARR calculation flow |
| `*.png` | Screenshots of the three tabs and the dashboard |

### What the bundle contains (105 components)
| Area | Components |
|---|---|
| Revenue Insights tab | LWC `rrvRevenueInsights` · FlexiPage and Tab `RRV_Revenue_Insights` · Apex `RRV_RevenueInsightsController`, `RRV_RevenueMovementService`, with tests |
| ACV Insights tab | LWC `rrvArrPortfolio`, `rrvArrBridgeChart`, `rrvArrRampChart`, `rrvRenewalForecast`, `rrvArrUtils` · FlexiPage and Tab `ARR_Insights` |
| Usage & Revenue tab | LWC `usageRevenueDashboard` · FlexiPage and Tab `Usage_Revenue_Dashboard` · Apex `UsageRevenueDashboardController`, with test |
| ARR engine | 16 Opportunity and 14 Quote `RRV_*` fields · flows `RRV_Calculate_Quote_ARR`, `RRV_Quote_Auto_ARR`, `RRV_Quote_ARR_To_Opportunity`, `RRV_Opp_Synced_Quote_ARR`, `RRV_Run_ARR_Calcs` · Quote action **Run ACV Calcs** |
| Movement fields | 30 `RRV_*` fields on Account, AssetAction, AssetStatePeriod and QuoteLineItem |
| Supporting fields | `Quote.RLM_TermMonths__c`, `QuoteLineItem.RLM_Product_Family__c` |
| Reporting | 3 report types · folder Revenue Insights (R1–R10) · folder Revenue Insights Dashboards (dashboard) |
| App and access | App `RRV_Revenue_Reporting` · permission set `RRV_Revenue_Insights` |

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-flight checks
```bash
# Existing ARR fields/flows WILL BE OVERWRITTEN by the bundle versions; back them up if present,
# and confirm with the user via AskUserQuestion before deploying over them
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName FROM FlowDefinition WHERE DeveloperName LIKE 'RRV_%'"
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT TableEnumOrId, DeveloperName FROM CustomField WHERE DeveloperName LIKE 'RRV_%'"

# Name collisions: folders, tabs, app, permission set
sf data query --target-org "$ORG" -q "SELECT DeveloperName, Type FROM Folder WHERE DeveloperName IN ('Revenue_Insights','Revenue_Insights_Dashboards')"
sf org list metadata --target-org "$ORG" --metadata-type CustomTab | grep -E "RRV_Revenue_Insights|ARR_Insights|Usage_Revenue_Dashboard"

# Revenue Cloud data present
sf data query --target-org "$ORG" -q "SELECT CategoryEnum, COUNT(Id) FROM AssetAction GROUP BY CategoryEnum"
```

### Step 2: Unpack the bundle
```bash
python3 -I unpack.py revenue-dashboards-source.json ./revenue-reporting
# Expect: "Wrote 142 files" and "Checksum OK" (v2.1 bundle: SHA-256 8c90911e…, ConstraintNodeStatus column removed)
cd revenue-reporting
```
The project is a ready-to-push Salesforce DX repo (README, manifest, scripts, `.gitignore`, `.forceignore`).

### Step 3: Validate (no changes)
```bash
bash scripts/deploy.sh "$ORG" --validate
```
This check-only deploy runs the 3 Apex test classes (15 tests). In the source demo org, all passed; coverage was 100% (`RRV_RevenueInsightsController`), 89% (`RRV_RevenueMovementService`) and **83%** (`UsageRevenueDashboardController`, which showed 100% in the source org). Check-only deploys can report "tests 0" in trial orgs; run the tests explicitly after the deploy. A single check-only pass over everything reports any report error as a dashboard error ("no Report named …"); if that happens, use the staged validate in [reference.md](reference.md).

### Step 4: Deploy
```bash
bash scripts/deploy.sh "$ORG"
```
The script runs in this order:
1. Fields
2. Report types
3. Apex (with tests)
4. Lightning components
5. ARR flows and quick action
6. Pages, tabs, app and permission set
7. Report folder and reports
8. Dashboard folder and dashboard

It then assigns the permission set to the deploying user, schedules the nightly 2:00 AM job and runs the first recalculation. If you can't run bash, follow the same order by hand (8-step table in [reference.md](reference.md)). Run the tests after the deploy:
```bash
sf apex run test --target-org "$ORG" -n RRV_RevenueMovementServiceTest -n RRV_RevenueInsightsControllerTest -n UsageRevenueDashboardControllerTest -c -r human -w 15
```
Expect 15 passing. The nightly "2:00 AM" job runs in the **running user's** time zone (the source demo org admin was UTC+5:30, so NextFireTime showed 20:30 UTC).

### Step 5: Post-deploy
1. **Assign access** to other users:
   ```bash
   sf org assign permset --name RRV_Revenue_Insights --target-org "$ORG" --on-behalf-of {{USERNAME}}
   ```
2. **Open the Revenue Reporting app,** or add the three tabs to an existing app (App Manager › Edit › Navigation Items).
3. **Refresh the dashboard** (Revenue Insights Dashboards › Revenue Insights › Refresh) once the recalculation batch finishes (Setup › Apex Jobs). By API: `sf api request rest "/services/data/v$API_VERSION/analytics/dashboards/<id>" --method PUT --body '{}' --target-org "$ORG"` (an empty PUT is rejected).
4. **Optional:** add the **Run ACV Calcs** action to the Quote page for manual ARR recalculation. Quote ARR also recalculates automatically after each reprice.
5. **Calculate ARR on existing quotes.** The ARR flows run when a quote reprices, so older quotes need a reprice or Run ACV Calcs before they show in ACV Insights and the forecast. Ask the user (AskUserQuestion) before repricing existing quotes.

## How the numbers are calculated

| Mechanism | What it populates |
|---|---|
| **Formula fields** (live) | ARR = MRR × 12; prior and new ARR; ramp step; term months; list annual; discount impact; net annualized ACV; prorated amount; partial-year flags; contract year on quote lines |
| **Apex batch** `RRV_RevenueMovementService` (nightly at 2:00 AM, the tab's refresh button, or the "Recalculate Revenue Insights" flow action) | Motion classification, deal links (Opportunity, Order, Quote), account first purchase date, ramp context on state periods, quote line motion |
| **Flows** (ARR engine) | Quote and Opportunity ARR fields: recalculated when a quote finishes pricing, then copied to the opportunity from the synced (or most recent) quote |
| **LWC controllers** | Read-only aggregations for the tabs |

### Motion classification (Asset Actions)
The deal is found through: Asset Action → Asset Action Source → Order Item (via Order Item Detail when needed) → Order → Quote → Opportunity.

| Category | Motion |
|---|---|
| Initial Sale | **New Logo**. The source is **Added Product** if it came from an amendment or renewal quote, an "Add" quote line, or an Add-On / Existing Business opportunity. It is **New Business Opp** if the opportunity is New Business or New Customer, or if it is the account's first purchase. |
| Renewals | **Renewal Uplift / Decrease / Flat**, by the sign of MrrChange (change only) |
| Upsells, Cross-Sells, Upgrades | **Upsell** (> 0), **Downsell** (< 0), **No Change** (0) |
| Downsells | **Downsell** |
| Cancellations | **Churn** |

- **Ramp years:** Years 2 and later of a ramp ("Year N" state-period segments) count as Ramp Upsell or Ramp Downsell, using the step from the previous ramp year. Amendment and renewal changes are not double counted.
- **Customer type:** New Logo motions count as New Logo; everything else counts as Existing Customer.

### Commission values (quote lines; the "Year-by-Year ACV & Commission" view)
| Field | Formula |
|---|---|
| Term Months | (End − Start + 1 days) ÷ 30.44, rounded (12 if blank) |
| List Annual Value | TotalLineAmount × 12 ÷ Term Months |
| Discount Impact | TotalLineAmount − NetTotalPrice (bundle, manual, partner and ramp adjustments together) |
| **Net Annualized ACV** (commissionable) | NetTotalPrice × 12 ÷ Term Months |
| Prorated Booked | NetTotalPrice |
| Contract Year | Number from SegmentName ("Year 2"); otherwise years from the quote start date |
| Partial Year | Term Months not a multiple of 12 |

### Quote line motion (forecast)
| Quote action | Motion |
|---|---|
| Add or blank | New Logo |
| Amend | Expansion |
| Renew | Renewal |
| Cancel | Churn |
| No Change | No Change |

## Reports and dashboard
| # | Report | Shows |
|---|---|---|
| R1 | ARR Movement by Motion | ARR change by motion (bar chart) |
| R2 | ARR Movement by Deal | Account › Opportunity × motion |
| R3 | Renewal Deltas (Prior vs New ARR) | Prior ARR, change and new ARR on renewals |
| R4 | New Logo vs Existing Customer Growth | Month × customer type (stacked chart) |
| R5 | Ramp Upsell (Years 2 and 3) | Ramp steps by account |
| R6 | Year-by-Year ACV (Assets) | Account › Product × contract year |
| R7 | Quote ACV and Commission Detail | Quote › contract year: list, discount, net annualized, prorated |
| R8 | ARR Forecast by Stage | Open pipeline: stage × close quarter |
| R9 | Forecast Year 1-3 ARR | Open pipeline by close quarter |
| R10 | Pipeline by Product Family | Open opportunity products by family |

The **Revenue Insights** dashboard has 12 components:

| Kind | Components |
|---|---|
| Metrics (3) | Net ARR change; open pipeline Net New ARR; forecast Year 1 ARR |
| Charts | ARR by motion; new logo vs existing; ARR by deal; ramp upsell by account; year-by-year ARR; forecast by stage and quarter; pipeline by product family |
| Tables | Renewal deltas; quote commission view |

## Verify
1. **Report total matches the raw data.** The R1 grand total should equal:
   ```bash
   sf data query --target-org "$ORG" -q "SELECT SUM(MrrChange) FROM AssetAction"   # × 12 = R1 total
   ```
   In the source org: $13,331,018.51 both ways.
2. **Renewals show only the change:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Asset.Name, RRV_Prior_ARR__c, RRV_ARR_Change__c, RRV_New_ARR__c FROM AssetAction WHERE RRV_Motion__c = 'Renewal Uplift' LIMIT 5"
   ```
   Example: $60,000 to $63,000 shows +$3,000.
3. **Ramp Year 2 counts as upsell:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Asset.Name, SegmentName, RRV_Prior_Period_ARR__c, RRV_ARR__c, RRV_Ramp_Step_ARR__c FROM AssetStatePeriod WHERE RRV_Ramp_Step_ARR__c != 0 LIMIT 5"
   ```
4. **Partial-year commission values:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT Product2.Name, RRV_Term_Months__c, RRV_Annualized_Net_ACV__c, RRV_Prorated_Booked_Amount__c FROM QuoteLineItem WHERE RRV_Is_Partial_Year__c = true AND NetTotalPrice > 0 LIMIT 5"
   ```
   Prorated should be below annualized (example: 9 months, $56,022 vs $74,696).
5. **All three tabs render** in the Revenue Reporting app, and the dashboard shows data after a refresh.

## Notes and limitations
- **Discount impact isn't split by type:** bundle, manual, partner and ramp adjustments are combined.
- **Classification timing:** classification refreshes nightly and on demand from the Revenue Insights tab; formula fields are always live.
- **Demo names:** the screenshots show demo company names and figures from the source org.
- **Bundled README:** the bundle's `README.md` repeats this guide for GitHub use and includes a demo script in `docs/demo-script.md`.

## Related recipes
- **RC-61 Lifecycle · Renewals, Amendment Upsell & Date Sync:** creates the renewal and amendment activity these dashboards analyse.
- **RC-62 Lifecycle · Renewal Quote from Opportunity (v2):** the Renewal Quote action.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) before deleting, deactivating or deploying destructive changes.
1. Delete the scheduled job: Setup › Scheduled Jobs › *RRV Revenue Insights Nightly*.
2. Remove the three tabs from any apps you added them to (retrieve the app fresh, remove `<tabs>` entries, deploy at `$API_VERSION`).
3. Unassign `RRV_Revenue_Insights` from users: `sf data delete record -s PermissionSetAssignment -i <assignmentId> -o "$ORG"` (query ids by `PermissionSet.Name = 'RRV_Revenue_Insights'`).
4. Deploy a destructive changes manifest built from the bundle's `manifest/package.xml` (`sf project deploy start --manifest manifest/package.xml --post-destructive-changes manifest/destructiveChanges.xml --api-version $API_VERSION -o "$ORG"`). Delete in this order: dashboard and reports (and folders), then pages, tabs, app and permission set, then Apex and LWC, then flows and quick action, then fields.
5. The ARR fields and flows overwrite existing versions if the org already had them. Restore from the backup taken in Step 1.
6. Verify no `RRV_` rows remain in `FlowDefinitionView` or `CustomField`. Field data already calculated is lost with the fields and cannot be recovered.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
