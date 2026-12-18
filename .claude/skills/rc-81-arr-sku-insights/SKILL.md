---
name: rc-81-arr-sku-insights
description: "Use when adding the ARR & SKU Insights tab and SKU dashboards (ARR, MRR, growth, pipeline) from asset state periods. Not for the ARR movement dashboards (RC-80) or billing analytics (RC-82)."
---

# RC-81 Analytics · ARR & SKU Insights

> **RC-00:** optional Analytics module, owned by **A4**, Wave 3. **Renamed** from "RC-70 Revenue Insights & SKU Dashboards" so it can sit next to **RC-80** (whose main tab is also called Revenue Insights). The tab, app page, component, default title and permission-set labels now read **ARR & SKU Insights**. The dashboard folder is now `RI_SKU_Dashboards` (RC-80 owns `Revenue_Insights_Dashboards`), and the report folder is `Revenue_Insights_Reports`, label "ARR and SKU Insights Reports" (RC-80 uses `Revenue_Insights`; the labels look alike in the Reports tab). Either recipe can go first. API names stay `RI_*`. **Don't deploy `Revenue_Insights_Dashboards.dashboardFolder-meta.xml`** if you see it in this reference: it's the superseded folder file (RC-80 owns that folder); use `RI_SKU_Dashboards.dashboardFolder-meta.xml`. **History seeding (Step 6) runs only in a disposable org or on the click-path capture set**, never on live storyline accounts (it creates activated orders and contracts). QuantumBit: ARR excludes the family in `EXCLUDED_FAMILY` (`Services`); if the catalog also uses `Expert Services` or `Labor` for one-time work, change the check to a set.

## Overview
Adds two recurring-revenue views to a Revenue Cloud (RLM) org, branded for any customer:

1. **ARR & SKU Insights:** a custom Lightning tab (LWC + Apex) built on asset state periods and asset actions. It shows:
   - headline ARR, MRR, year-over-year growth, net new ARR, active customers, and open and weighted pipeline;
   - a month-by-month ARR trend;
   - an **ARR bridge** (new business, new product, more seats, contraction, churn);
   - growth by motion per month and the products with the most growth;
   - pipeline by stage and by product;
   - a recent asset-action feed.

   A product and family filter applies to every panel. Branding (title, logo, colours, text) is set in App Builder, with no code changes.
2. **SKU Visibility:** a standard report dashboard with 5 reports: SKU Pipeline, SKUs by Account, Expansion by SKU, Bundle Entitlements and What They Bought.
3. **History seeding (optional):** a script that creates backdated customers (quote → order → assets → contract → amendment, downsell or cancellation), so a fresh demo org shows a 12-month trend.

Built and run in a customer demo org (Nov–Dec 2026): $428K ARR, +121% YoY, 9 customers. The generic files in this recipe (prefix `RI_`) passed a full **check-only deploy** against that org on 2026-12-14.

| Component | File(s) | Notes |
|---|---|---|
| Motion field | `RI_Motion__c.field-meta.xml` (AssetAction) | Text formula: New business / New product (mid-term) / More seats / Renewal / Fewer seats / Other. Shared by both dashboards |
| Apex | `RI_RevenueInsightsController.cls` (+meta), `RI_RevenueInsightsControllerTest.cls` (+meta) | `getFilterOptions`, `getRevenue(productCode, family, months)`, `getPipeline(productCode, family)`; all cacheable |
| LWC | `riRevenueInsights.{js,html,css,js-meta.xml}` | Charts are plain SVG (no chart library). App Builder properties for branding |
| Page, tab, access | `RI_Revenue_Insights.flexipage-meta.xml`, `RI_Revenue_Insights.tab-meta.xml`, `RI_Revenue_Insights.permissionset-meta.xml` | App page, *ARR & SKU Insights* tab, permission set (Apex class, tab, Motion field read) |
| Report type | `RI_Assets_with_Asset_Actions.reportType-meta.xml` | Asset (base) with an inner join to AssetActions |
| Reports + dashboard | `RI_*.report-meta.xml` (5), `Revenue_Insights_Reports-meta.xml`, `RI_SKU_Visibility.dashboard-meta.xml`, `RI_SKU_Dashboards.dashboardFolder-meta.xml` | Pre-generated with an all-products filter. Regenerate with `gen_sku_dashboards.py` to change the prefix, folders, title, running user or SKU filter |
| History seeding | `seed-history.py`, `seed-history.example.json` | Optional. The JSON drives everything; the example customers are the example |
| Project | `sfdx-project.json` | API 66.0 |

## Prerequisites

### Required Connections
- Salesforce org with System Administrator access and Revenue Cloud / Revenue Lifecycle Management: assets with lifecycle management, AssetStatePeriod and AssetAction. Pass `"$ORG"` literally.

### Other Requirements
- **Recurring revenue data:** assets with `AssetStatePeriod.Mrr` (they come from activated orders). With no history, the trend is flat. Run the optional seeding (Step 6) in a fresh org.
- For seeding:
  - Term Annual price book entries for the products used;
  - the base RLM order-activation flow (`RLM_Submit_Order_on_Activation`, which creates the assets);
  - USD accounts (or price book entries in each account's currency);
  - Python 3.
- A logo image for the brand (optional).
- Use the the `sf-deploy` skill for the deploy pattern and browser automation (Claude in Chrome or the Playwright MCP) for App Builder.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-check
```bash
sf data query --target-org "$ORG" -q "SELECT COUNT(Id) n FROM AssetStatePeriod WHERE Mrr != null AND Mrr != 0"
sf data query --target-org "$ORG" -q "SELECT Family, COUNT(Id) n FROM Product2 WHERE IsActive = true GROUP BY Family"
sf data query --target-org "$ORG" --use-tooling-api -q "SELECT Name FROM ApexClass WHERE Name LIKE 'RI_RevenueInsights%'"
sf data query --target-org "$ORG" --use-tooling-api -q "SELECT DeveloperName FROM CustomField WHERE TableEnumOrId = 'AssetAction' AND DeveloperName = 'RI_Motion'"
```
- If `RI_` components already exist, stop and ask before overwriting them.
- **Excluded family:** ARR excludes the product family `Services` (one-time professional services). If the catalog names it differently, edit `EXCLUDED_FAMILY` in the controller.
- If the org already has an equivalent Motion field (for example `<P>_Motion__c` from another demo build), you can keep ours alongside it. Both read the same platform fields.

### Step 2: Lay out the project
```bash
P={{WORKDIR}}/rc70; D=$P/force-app/main/default
mkdir -p $D/{classes,lwc/riRevenueInsights,flexipages,tabs,permissionsets,objects/AssetAction/fields,reportTypes}
cp sfdx-project.json $P/
cp RI_RevenueInsightsController*.cls* $D/classes/
cp riRevenueInsights.* $D/lwc/riRevenueInsights/
cp RI_Revenue_Insights.flexipage-meta.xml $D/flexipages/
cp RI_Revenue_Insights.tab-meta.xml $D/tabs/
cp RI_Revenue_Insights.permissionset-meta.xml $D/permissionsets/
cp RI_Motion__c.field-meta.xml $D/objects/AssetAction/fields/
cp RI_Assets_with_Asset_Actions.reportType-meta.xml $D/reportTypes/
# never copy Revenue_Insights_Dashboards.dashboardFolder-meta.xml (superseded; RC-80 owns that folder)
```
Then generate the reports and dashboard. Edit the SETTINGS block of `gen_sku_dashboards.py`:
- **`RUNNING_USER` is required:** the username of an active admin in the target org.
- Optional: `SKU_CODE_PREFIX` (for example `DEMO-`) to limit the reports to the demo catalog, plus the folder names, dashboard title and `BUNDLE_LABEL`.

Run it from the project root:
```bash
cd $P && python3 gen_sku_dashboards.py
```
It writes `force-app/main/default/reports/...` and `dashboards/...`, including the dashboard folder file named `<Folder>.dashboardFolder-meta.xml`. If you'd rather use the shipped pre-generated report files, copy them into the same structure and replace `admin@example.com` in the dashboard file.

### Step 3: Validate, then deploy
```bash
cd $P
sf project deploy start --target-org "$ORG" --source-dir force-app --dry-run --test-level RunSpecifiedTests --tests RI_RevenueInsightsControllerTest --wait 30
sf project deploy start --target-org "$ORG" --source-dir force-app --test-level RunSpecifiedTests --tests RI_RevenueInsightsControllerTest --wait 30
sf apex run test --target-org "$ORG" --class-names RI_RevenueInsightsControllerTest --result-format human --wait 15
```
- In one pass, the deploy order (field → report type → classes/LWC → page/tab/permission set → report folder → reports → dashboard folder → dashboard) is resolved automatically. If you deploy in pieces, keep that order.
- Some demo orgs skip tests during deploys, which shows as "tests 0". **Always run the test class afterwards.**
- The tests use `SeeAllData=true`. They check that the growth bridge reconciles to net new ARR, that the series has months + 1 points, and that ARR = MRR × 12.

### Step 4: Access and navigation
```bash
sf org assign permset --target-org "$ORG" --name RI_Revenue_Insights --on-behalf-of <presenter username>
```
Don't assign it to other users unless asked.

To add the tab to the demo app (for example `RLM_Revenue_Cloud`):
1. Retrieve the CustomApplication **fresh**.
2. Insert `<tabs>RI_Revenue_Insights</tabs>` after `standard-Asset`, keeping every existing tab.
3. Deploy it.
4. Back up the retrieved app before deploying. This overwrites an existing app definition, so confirm with the user via AskUserQuestion first.

### Step 5: Brand it (App Builder)
In the browser, go to Setup → Lightning App Builder → **ARR & SKU Insights** (app page) → select the component, set its properties, and save.

| Property | Meaning | Neutral default | Example |
|---|---|---|---|
| Title | Header title | ARR & SKU Insights | Acme ARR & SKU Insights |
| Eyebrow text | Small line above the title | Revenue Cloud · Recurring revenue | (default) |
| Subtitle | Line under the title | ARR and MRR from asset state periods · … | (default) |
| Logo static resource name | An image static resource; blank hides the logo | (blank) | `Acme_Logo` |
| Accent colour (hex) | Highlights, trend area, new-product bars, selection | #0176D3 | `#FEC62E` |
| Dark colour (hex) | Header band, headline numbers, new-business bars | #032D60 | `#111111` |
| Pipeline-by-product subtitle | Panel sub-heading | Products on open quotes and opportunities | Acme SKUs on open quotes and opportunities |

To create the logo static resource: deploy a `StaticResource` (contentType `image/png`, cacheControl Public), or reuse the brand's existing one.

You can also set the properties without the browser. Add `<componentInstanceProperties><name>accentColor</name><value>#FEC62E</value></componentInstanceProperties>` (one per property) under the component instance in `RI_Revenue_Insights.flexipage-meta.xml`, then redeploy.

The status colours (green for growth, amber for contraction, red for churn) stay fixed so they keep their meaning in any brand.

### Step 6 (optional): Seed backdated history
1. Copy `seed-history.example.json` to `seed-history.json`.
2. Set `orgAlias`, then define 4–8 customers:
   - each needs an `accountId`, `start` date in the past, `months`, and `lines` (`[productCode, qty]`);
   - set `bundle: true` for bundle products;
   - give each one **event**: `amend` with `quantityChange` (positive = more seats, negative = downsell) and an optional `addProductCode` and `addQuantity` (new product mid-term), or `cancel` with a `productCode`.
   - Spread the start dates over the past 12–18 months, so the trend and bridge show every motion.
3. Rename `seed-history.py` to `seed-history.py`. Run the first customer and check it, then run the rest:
```bash
python3 seed-history.py seed-history.json all <firstKey>
python3 seed-history.py seed-history.json all
```
   The script is idempotent: ids go into `seed_state.json`, and a re-run skips finished steps. Run customers one at a time, never in parallel.
4. Record the created opportunity, quote, order and contract ids for cleanup.

## Verify
1. **Headline numbers:**
   ```bash
   sf data query --target-org "$ORG" -q "SELECT SUM(Mrr) mrr FROM AssetStatePeriod WHERE Mrr != 0 AND StartDate <= TODAY AND (EndDate = null OR EndDate >= TODAY) AND Asset.Product2.Family != 'Services'"
   ```
   The tab's ARR should be about the sum × 12, after the downsell correction (see Troubleshooting).
2. **Bridge:** new business + new product + more seats + contraction + churn = net new ARR (the test asserts this).
3. **Browser:**
   - Open the ARR & SKU Insights tab. It shows the brand, the trend has points, and selecting a product in "Top growth products" filters every panel.
   - The pipeline panels list open opportunities.
4. **Reports:**
   ```bash
   sf api request rest "/services/data/v$API_VERSION/analytics/reports/<reportId>?includeDetails=true" --target-org "$ORG"
   ```
   Check each report for rows and groupings, then open the SKU Visibility dashboard.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) before deleting, deactivating or deploying destructive changes.
1. Remove `<tabs>RI_Revenue_Insights</tabs>` from the app edited in Step 4: retrieve the app fresh, delete the entry, deploy at `$API_VERSION` (or redeploy the backup taken in Step 4).
2. Unassign `RI_Revenue_Insights` from the presenter: `sf data delete record -s PermissionSetAssignment -i <assignmentId> -o "$ORG"`.
3. Deploy a destructive change set (`sf project deploy start --manifest <manifest> --post-destructive-changes destructiveChanges.xml --api-version $API_VERSION -o "$ORG"`) for, in order: the dashboard and reports (then their folders), flexipage `RI_Revenue_Insights`, tab, permission set `RI_Revenue_Insights`, LWC `riRevenueInsights`, classes `RI_RevenueInsightsController*`, the report type `RI_Assets_with_Asset_Actions`, field `AssetAction.RI_Motion__c`, and the logo `StaticResource` if you created one.
4. If you ran Step 6, delete the opportunities, quotes, orders and contracts whose ids you recorded. Activated orders and contracts can't be deleted; leave them.
5. Verify no `RI_RevenueInsights%` class or `RI_Motion` field remains (the Step 1 tooling queries return zero rows). Values stored in `RI_Motion__c` are lost with the field.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
