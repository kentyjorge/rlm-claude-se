# rc-80-revenue-dashboards: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Deploy by hand (8 steps, alias written literally)
`scripts/deploy.sh` passes the alias as a shell variable (`$ORG`). Where commands must name the org literally, run the same 8 steps by hand (`D=force-app/main/default`):

| # | Command |
|---|---|
| 0 | Replace `REPLACE_WITH_RUNNING_USER@example.com` in `$D/dashboards/Revenue_Insights_Dashboards/Revenue_Insights.dashboard-meta.xml` with the admin username (a small Python replace; keep a backup) |
| 1 | `sf project deploy start --target-org "$ORG" --source-dir $D/objects --wait 30` |
| 2 | `… --source-dir $D/reportTypes` |
| 3 | `… --source-dir $D/classes --test-level RunSpecifiedTests --tests RRV_RevenueMovementServiceTest --tests RRV_RevenueInsightsControllerTest --tests UsageRevenueDashboardControllerTest` |
| 4 | `… --source-dir $D/lwc` |
| 5 | `… --source-dir $D/flows --source-dir $D/quickActions` |
| 6 | `… --source-dir $D/flexipages --source-dir $D/tabs --source-dir $D/applications --source-dir $D/permissionsets` |
| 7 | `… --source-dir $D/reports` |
| 8 | `… --source-dir $D/dashboards` |
| post | `sf org assign permset --target-org "$ORG" --name RRV_Revenue_Insights`; `sf apex run --target-org "$ORG" --file scripts/apex/schedule.apex`; `sf apex run --target-org "$ORG" --file scripts/apex/recalculate.apex` |

## Staged validate (without the dashboard)
A single check-only pass over all of `force-app` reports any report error as a dashboard error ("no Report named …"), which hides the real cause. Validate without `dashboards/` first:
```bash
sf project deploy validate --target-org "$ORG" --source-dir force-app/main/default/objects --source-dir force-app/main/default/reportTypes --source-dir force-app/main/default/classes --source-dir force-app/main/default/lwc --source-dir force-app/main/default/flows --source-dir force-app/main/default/quickActions --source-dir force-app/main/default/flexipages --source-dir force-app/main/default/tabs --source-dir force-app/main/default/applications --source-dir force-app/main/default/permissionsets --source-dir force-app/main/default/reports --test-level RunSpecifiedTests --tests RRV_RevenueMovementServiceTest --tests RRV_RevenueInsightsControllerTest --tests UsageRevenueDashboardControllerTest --wait 60
```
The dashboard is deployed in step 8.

## Troubleshooting

### Issue: Report type deploy fails with "Could not find field X in table Y"
Some standard fields aren't reportable in custom report types: AssetActionNumber, AssetStatePeriodNumber, IsLocked, MayEdit, Asset ProductCode, ProductFamily and StockKeepingUnit. Some don't exist in every org: **`ConstraintNodeStatus`** on Asset State Periods was missing in the source demo org (Dec 15) and is removed from the v2.1 bundle (no report used it). The failure cascades: R5 and R6 fail with "invalid report type", then the dashboard with "no Report named …". The bundled report types already leave these out. If you add columns, remove any field the deploy rejects.

### Issue: Dashboard deploy errors
- **Missing values:** dashboards need a running user (filled in by `deploy.sh`), and chart components need `sortBy`, `chartAxisRange` and indicator colours on metrics. All are in the bundled file.
- **Unknown running user:** if you deploy without the script, replace `REPLACE_WITH_RUNNING_USER@example.com` first.

### Issue: Dashboard components show no data
Refresh the dashboard after the first recalculation batch completes. Asset reports are scoped to all records (organization scope), so the running user needs read access to Assets, Asset Actions and Asset State Periods.

### Issue: Ramp upsell looks far too high
The Ramp Step formula must treat blanks as blanks, not as zero. Otherwise, renewal-term periods in Year 2 and later count their full ARR as a step. The bundled field uses `BlankAsBlank` and returns 0 when there is no prior ramp segment.

### Issue: Every ramped line shows "Partial" and ACV looks low
Term months must come from the day count (a 365-day segment is 12 months), not from calendar-month difference + 1, which gives 13. The bundled formula uses days ÷ 30.44.

### Issue: Some quote lines have no Line Motion
Quote lines on incomplete quotes with no total price can't be saved by the classification job ("total price must be specified"). They are left unclassified and fall out of motion-based reporting.

### Issue: "Expected --test-level=NoTestRun to be one of…"
`sf project deploy validate` doesn't accept NoTestRun. Use the script's `--validate` (RunSpecifiedTests), or `sf project deploy start --dry-run --test-level NoTestRun`.

### Issue: ACV Insights or the forecast are empty
Quote and Opportunity ARR fields are filled by the ARR flows when a quote finishes repricing. Reprice the quotes or use **Run ACV Calcs**, and make sure the opportunity syncs a quote (or has a recently calculated one).

## Field notes (the source demo org, Dec 15, 2026)
- All 8 steps succeeded after removing `ConstraintNodeStatus`. 15/15 tests passed. The nightly job was scheduled and the first recalculation classified **55** asset actions (New Logo 42, Upsell 4, Renewal Flat 6, Renewal Uplift 1, Downsell 2).
- R1 and the dashboard show **$588,475** ARR movement = SUM(MrrChange) × 12.
- **Explain the two ARR numbers in demos:** RC-80's Revenue Insights shows ARR **movement** (sum of changes × 12). RC-81's ARR & SKU Insights shows **current** ARR (point-in-time MRR × 12; about $238K there). They differ by design.
- Older quotes need a reprice or **Run ACV Calcs** before they appear in ACV Insights and the forecast. Don't reprice without the user's OK.
- **Run order vs RC-81:** either order; no shared API names. RC-80 owns report folder `Revenue_Insights` and dashboard folder `Revenue_Insights_Dashboards`; RC-81 uses `Revenue_Insights_Reports` and `RI_SKU_Dashboards`.
