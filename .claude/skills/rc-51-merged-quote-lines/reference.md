# rc-51-merged-quote-lines: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting and gotchas

1. **Unmapped tokens render blank, with no error.** Every `{{Token}}` in the Word file needs a matching output field from the data mappers. The sample file contains `{{AccountName}}`, `{{BillingStreet}}`, `{{BillingCity}}`, `{{BillingState}}`, `{{BillingPostalCode}}`, `{{SalesRep}}`, `{{CreatedDate}}` and `{{ExpirationDate}}`, but the extract doesn't map them, so they print empty ("QUOTE CREATED:" with no date). To fix it, add extract mappings from `Quote:Account.Name`, `Quote:BillingStreet` and so on, add pass-throughs in the transform, and add the names to `tokenList`.
2. **`tokenList` must name every token,** using `MergedLine:Field` for fields inside the repeat block.
3. **Data mappers show `IsActive = false` but still work.** The template calls them by name. Don't change that to try to "fix" a generation problem.
4. **Merged rows are deleted and reinserted on every relevant line change.** Their Ids aren't stable, so never reference them from other records.
5. **The trigger never surfaces errors.** If merged rows look stale, run `QLM_MergedLineService.rebuild(...)` directly in anonymous Apex to see the exception, then check debug logs for `Quote merged line rebuild failed`.
6. **Quotes that existed before deployment** have no merged rows until a line changes. Backfill them (build step 5).
7. **Prices too close to merge correctly.** Lines that differ only beyond the fourth decimal merge into one row. This is intentional; adjust the scale if your pricing needs more.
8. **Order comes from record insert order** (`Sort__c` 1..n). The transform doesn't re-sort, so keep the extract's child query in default order or add an explicit sort on `Sort__c`.
9. **Revenue Cloud pricing timing.** Merged rows refresh when pricing writes NetUnitPrice and NetTotalPrice. If a document is generated mid-reprice, it can show the previous prices. Reprice first, then generate.

- **Verified upstream (Release 264):**
  - Each document template references exactly **one Extract and one Transform** data mapper by name.
  - **Set the template to Draft before** replacing its .docx or changing mapper names or the output file name, then reactivate it after the edit. Editing `TargetOutputFileName` or `MapperOmniDataTransformName` while it's active isn't allowed.
  - **Generate a test document after every template or mapper change**; a successful save isn't proof.
- **Mapper pitfalls that fail silently:**
  - Extract `InputFieldName` uses colons (`Quote:Account:Name`), not dots.
  - Every mapper item needs an `OutputObjectName`; null causes empty output.
  - Duplicate object query items can make the whole Extract return nothing.
  - Image tokens take a ContentDocument Id (`069…`), not a ContentVersion Id, and need both `width` and `height`.
- Source: Revenue Cloud Base Foundations (Apache 2.0), document generation, reviewed 05fd64ac.


## v3 note: RC-50 two-stage templates (Dec 2026)
RC-50 now always builds **QB_Customer_Quote** from golden assets (Stage 1) and makes customer copies with `brand_clone.py` (Stage 2). To add merged lines to a customer quote, start from the Stage 2 copy, not from a shipped RLM template:
- Add the `MergedLine` section and its mapper items to the **customer copy only** (`<PFX>_Customer_Quote`). Never change QB_Customer_Quote or the golden mappers; they're the shared data contract.
- Run RC-50's `check_template.py` afterwards. The item counts are no longer 70 / 68, so pass your new counts with `--expect-extract` / `--expect-transform`.
- Keep the v3 layout rules: paragraph bottom borders for dividers, and table widths scaled to 9,360 twips.
