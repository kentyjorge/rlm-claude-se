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

## Verified upstream (Release 264)
Source: mesh-mesh-rev v2.9, RC-83 review of Dec 15, 2026.
- Validate-only deploy to a second test org (the source org) **succeeded**. The service tests **pass, with 100% coverage**.
- **ChartJs** static resource: the source org already has an identical one (Chart.js 4.5.1, 208,522 bytes); Step 1's check covers it.
- No clash with RC-80, RC-81 or RC-82: none of them ships a ChartJs resource or uses these names.
- The QuantumBit Account page is `RLM_Account_Record_Page`. RC-02 doesn't touch the Account record page, so placing the component doesn't conflict with its page tidy.

## Version history
- **v1.1 (Dec 15, 2026):** renumbered RC-83 and made an optional Analytics module in RC-00; review notes.
- **v1.0 (Dec 15, 2026):** first published as RC-81.
