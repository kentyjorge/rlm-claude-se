# rc-01-demo-seed-data: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Batch failed with DUPLICATES_DETECTED
**Cause:** an active duplicate rule (Accounts or Contacts) blocks the insert, often because of an account with a similar name already in the org.
**Fix:** none needed by default. The loader drops the flagged accounts and retries the batch, so near-duplicates are not created. Known matches: "Global Media - GR" (vs Global Media) and "Windy City South Side" (vs Windy City Recreation). To load them anyway, temporarily set the Account/Contact duplicate rules to "Allow" (Setup -> Duplicate Rules), re-run, then restore the rules.

### Issue: Loader said "BATCH FAILED" but records were created
**Cause:** older copies of the loader didn't unwrap the CLI's `{statusCode, headers, body}` response, so successful batches (status 201) were reported as failed and their Ids weren't saved in `load-result.json`.
**Fix:** use the current `load_seed.py`. If an old copy already ran, re-run the current loader: existing accounts are skipped by name, and records created today can be found with `CreatedDate = TODAY`.

### Issue: "Cannot translate standard field: Account.Site" when deploying the label
**Cause:** standard field labels cannot be deployed as translations.
**Fix:** rename it through Setup -> Rename Tabs and Labels (Step 5).

### Issue: Batch failed with FIELD_CUSTOM_VALIDATION_EXCEPTION or REQUIRED_FIELD_MISSING
**Cause:** the target org has validation rules or required fields the source org didn't (e.g. a required custom field on Opportunity).
**Fix:** read the field name in the error. Either deactivate the rule during the load, or add a default for that field to every record in `seed-data.json` (add it under `fields`) and re-run.

### Issue: State or country values rejected (INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST on Billing/Shipping State or Country)
**Cause:** state and country picklists are enabled, and a value isn't a valid code. Some source values are full names, like "California" or "United States".
**Fix:** the loader keeps only 2-letter values and maps them to the code fields. Full names are dropped and listed in `droppedValues`. To keep them, replace them with ISO codes in `seed-data.json` (e.g. "United States" → "US", "California" → "CA").

### Issue: Stages or types look different from the source
**Cause:** the target org's Opportunity Stage or Type picklist doesn't have a value (e.g. "Negotiate", "Order Creation", "Existing Customer - Upsell").
**Fix:** add the values to the picklist (Setup → Object Manager → Opportunity → Fields) before loading. Otherwise unknown stages fall back to "Prospecting" and unknown types are left blank.

### Issue: Currency values dropped
**Cause:** multi-currency isn't enabled in the target org, so the CurrencyIsoCode field doesn't exist.
**Fix:** expected. Everything loads in the org's default currency. Enable multi-currency first if the 5 non-USD accounts matter.

### Issue: Two accounts share a website, or a website points at a different company
**Cause:** copy errors in the source data (e.g. Apex Dynamics carried Infinitech's website).
**Fix:** `complete_accounts.py` replaces a website whose domain is another account's own name slug, and lists each fix in the dry run. Websites that don't match any account are left alone; fix those by hand.

### Issue: Generated industry looks wrong
**Cause:** industry is inferred from words in the account name, and the first matching rule wins (e.g. "Trust" → Financial Services).
**Fix:** set Industry on the account before running the script (it never overwrites), or adjust `INDUSTRY_RULES` and re-run on the seed file.

### Issue: Contact creation failed with DUPLICATES_DETECTED
**Cause:** the org's contact duplicate rule matched a generated contact (same name and email as an existing one).
**Fix:** generated names and emails are unique per account domain, so this is rare. Change the contact by hand, or set the Contact duplicate rule to Allow, re-run `complete_accounts.py org`, then restore the rule.

## Notes
- The custom fields come from the Visual Edge IT demo: managed print and managed services, with Account lifecycle, print spend, lease and QBR fields, Opportunity branch/region/business-line/print/MSP amounts and checklist flags, and Contact buying role. They are kept in `seed-data.json` so the full data comes back in an org that has the same fields deployed. To bring them over, retrieve the CustomField metadata for those names from the source org and deploy them first.
- Firmographics (Industry, Employees, Annual Revenue, Website, Description) are generated for accounts that had none, and are fictional. Values that existed in the source org were kept as is.
- To refresh the data set from an org later, re-run the extraction: query all createable fields, drop Ids, owners, record types and system fields, and convert dates to `daysFromLoad` relative to the extraction day.
- Account names include demo-specific test accounts (e.g. "CEC Phase3 Check", "Probe Partner ZZ", "Manual Ramp Verify Acc"). Their old Account Site tags were removed from the seed, because the field is now the empty Demo Scenario field. Remove entries from `seed-data.json` if a cleaner list is wanted; `accounts-summary.csv` helps pick them.
