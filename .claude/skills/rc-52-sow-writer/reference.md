# rc-52-sow-writer: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "The AI did not return a draft" or AI Draft errors
**Cause:** Einstein generative AI or Prompt Builder is off, the user lacks the Prompt Builder user permission, or `BM_SOW_Section_Draft` is not active.
**Fix:** enable Einstein generative AI, assign the Prompt Template User permission set, and open Prompt Builder to confirm the template is active.

### Issue: Export PDF says "Resolve before exporting: After-hours line … is missing a start time or time zone"
**Cause:** a labor line marked after-hours (SKU ends with `-AH`) has no `BM_START_TIME` / `BM_TIME_ZONE` attribute values. This is a blocking warning by design.
**Fix:** fill the attributes on the quote line, or remove the after-hours line.

### Issue: Merge tokens stay as `[Customer Name]` etc.
**Cause:** the merge-field record is missing or inactive, its `Quote_Field__c` path is invalid, or the quote value is blank. Blank values intentionally leave the token. Quotes created from an opportunity often have no Quote Account; SOW Document falls back to the account for [Customer Name].
**Fix:** check `SOW_Merge_Field__c` records (tab "SOW Merge Fields") and the quote values.

### Issue: "You do not have permission to edit the statement of work"
**Cause:** the user lacks edit access to `Quote.SOW_Body__c` or the SOW objects.
**Fix:** assign the `SOW_Writer` permission set (Step 4).

### Issue: Saving in SOW Document replaced text written by SOW Writer or the CEC prompt
**Cause:** all three write `Quote.SOW_Body__c`. SOW Document assembles the field from its sections on every save.
**Fix:** expected. Use one tool per quote. The component flags an existing "legacy" body before the first save.

### Issue: Scope of Work lists everything under "Additional Services" with no descriptions
**Cause:** the catalog isn't the Blue Mantis one, and products have no SOW Scope text.
**Fix:** Step 7. Fill `Product2.SOW_Scope__c`, and set the catalog and category constants.

## Notes
- `QuoteSowHtml` (before insert/update on Quote) compacts `SOW_Body__c` whenever it changes, in every quote flow. Keep this in mind if another automation writes that field.
- `QuoteLineItem.RLM_Product_Family__c` is a formula (`TEXT(Product2.Family)`). Labor is detected where it equals `Labor`.
- The SOW Writer component is not placed on any page in the source org; SOW Document superseded it. CEC relied on the field-completion prompt plus the CEC template set.
- In the source org, 15 of 161 quotes had a Statement of Work and 5 quotes used the sectioned SOW Document (84 section records). The Visual Edge managed services products carry SOW Scope text, so their Scope of Work section reads cleanly.
