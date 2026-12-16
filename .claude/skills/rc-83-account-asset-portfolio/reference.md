# rc-83-account-asset-portfolio: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: The card shows "Unable to load asset data. Please refresh the page."
The Apex call failed. Usually the user lacks Apex class access (Step 5) or read access to Asset or Asset State Period. Check the browser console for the logged error.

### Issue: The card renders but the chart area is empty
- **No asset state periods:** the account has no assets with state periods (assets not created through orders).
- **Outside the window:** all periods fall outside the 25-month window (12 months back to 12 forward).
- **Chart.js didn't load:** look in the console for `[Portfolio] Chart.js load error`. The static resource name must be `ChartJs`, or match the renamed import. It must be a Chart.js 3+ UMD build that defines `window.Chart`.

### Issue: The component isn't listed in App Builder
It only appears on **Account** record pages. Check that the LWC deployed and that `isExposed` is true in its meta file.

### Issue: Deploy fails with "Invalid api version"
Lower `apiVersion` in the meta files and `sourceApiVersion` (see Prerequisites).

### Issue: The test fails on insert in the target org
The test inserts an Account, two Assets and AssetStatePeriods (with Amount set, which the source org required). If the target org has validation rules or required fields on these objects, adjust the test setup.
