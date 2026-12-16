# rc-80-revenue-dashboards: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Report type deploy fails with "Could not find field X in table Y"
Some standard fields aren't reportable in custom report types: AssetActionNumber, AssetStatePeriodNumber, IsLocked, MayEdit, Asset ProductCode, ProductFamily and StockKeepingUnit. The bundled report types already leave these out. If you add columns, remove any field the deploy rejects.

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
