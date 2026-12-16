---
name: rc-51-merged-quote-lines
description: "Use when a generated quote document should roll up lines with the same product and net unit price into one row. Not for ungrouped document layouts."
---

# Recipe: Merged (Rolled-Up) Quote Lines in a Generated Document

Collapse repeated quote lines into one document row when they share the **same product and the same net unit price**. Quantity and total are summed, and the row shows how many lines it represents. Lines of the same product at different prices stay separate.

Built and proven on the Customer demo org (Revenue Cloud, Release 264, API v68.0). Every file needed to rebuild it ships alongside this recipe. The files sit **flat** next to this guide; the table at the end says where each one goes in an SFDX project.

| | |
|---|---|
| Products | Revenue Cloud (Quotes), Document Generation, OmniStudio Data Mappers (OmniDataTransform), Apex |
| Result | 22 quote lines rendered as 8 document rows (quote 00000046) |
| Effort | About 1 hour to deploy and adapt; the Word file is the slowest part |

> Customer reference files (Apex, triggers, mappers, templates, `build_mappers.py`, `prep_docx.py`, example PDF) are git-ignored under `private/rc-51-merged-quote-lines/` and are not published. Names below use `Customer` for the original customer prefix; rename to your prefix.

## When to use this

Use it when a quote document should read like an order form, not a line dump. That fits quotes with ramp segments, groups (one line per property or site), or repeated add-ons, where the same product appears many times at the same price.

Don't use it when the document must show each line individually, for example per-group subtotals or per-line dates. In that case use the standard line repeat block on QuoteLineItem.

## How it works

The key design decision: **the merge is not done in the Word template or in the data mappers.** Document Generation's data mappers can't group and sum rows reliably. Instead, Apex keeps a small custom object of pre-merged rows in sync with the quote, and the template simply lists those rows.

```
QuoteLineItem change (insert / update / delete / undelete)
        │
        ▼
CustomerQuoteMergedLineTrigger (after triggers, QuoteLineItem)
        │  only when Quantity, NetUnitPrice, NetTotalPrice, Product2Id or SortOrder changed
        ▼
CustomerQuoteMergedLineService.rebuildSafely(quoteIds)
        │  query lines → merge → delete old rows → insert new rows (savepoint; never blocks the save)
        ▼
CustomerQuoteLineMerger.mergeLines()          ← the grouping algorithm
        │  key = Product2Id | NetUnitPrice rounded to 4 dp
        ▼
Quote_Merged_Line__c  (one row per quote + product + price)
        │
        ▼  user clicks "Create Proposal" on the Quote
Document generation job  (DataRaptorInput = {"Id": <QuoteId>})
        │
        ▼
CustomerMergedLinesExtract  (Extract data mapper)  → Quote + child Quote_Merged_Line__c → MergedLine[]
        │
        ▼
CustomerMergedLinesTransform (Transform data mapper) → pass-through to template tokens
        │
        ▼
Word template: {{#MergedLine}} … {{/MergedLine}} repeats one table row → DOCX → PDF
```

## The five components

| # | Component | Type | File(s) |
|---|---|---|---|
| 1 | `Quote_Merged_Line__c` | Custom object + 10 fields | `Quote_Merged_Line__c.object-meta.xml` + 10 `*.field-meta.xml` |
| 2 | `CustomerQuoteLineMerger` | Apex (`global`, `Callable`) | `CustomerQuoteLineMerger.cls` + test |
| 3 | `CustomerQuoteMergedLineService` | Apex (`without sharing`, invocable) | `CustomerQuoteMergedLineService.cls` + test |
| 4 | `CustomerQuoteMergedLineTrigger` | Apex trigger on QuoteLineItem | `CustomerQuoteMergedLineTrigger.trigger` |
| 5 | `CustomerMergedLinesExtract` / `CustomerMergedLinesTransform` + `Customer_Merged_Lines_Test` | 2 OmniDataTransforms + DocumentTemplate | `CustomerMergedLines*_1.rpt-meta.xml`, `Customer_Merged_Lines_Test_1.dt-meta.xml`, plus the Word file (see `word-template.md`) |

### 1. Custom object `Quote_Merged_Line__c`

Auto-number name `QML-{000000}`, sharing ReadWrite.

| Field | Type | Purpose |
|---|---|---|
| `Quote__c` | Lookup(Quote), relationship `Merged_Lines`, delete = SetNull | Parent link the extract filters on |
| `Product__c` | Lookup(Product2), delete = SetNull | Source product (null if the line had no product) |
| `Product_Name__c` | Text(255) | Name shown in the document |
| `Quantity__c` | Number | Summed quantity |
| `Unit_Price__c` | Currency | Net unit price (the merge key), numeric |
| `Total__c` | Currency | Summed net total, numeric |
| `Unit_Price_Display__c` | Text(40) | Preformatted price, e.g. `$0.207` |
| `Total_Display__c` | Text(40) | Preformatted total, e.g. `$1,234.50` |
| `Line_Count__c` | Number(18,0) | How many quote lines were merged |
| `Sort__c` | Number | Row order within the quote (1..n) |

Why both numeric and display fields: the data mappers pass values through as-is, so money is formatted in Apex. The numeric twins exist for reporting and sorting.

### 2. The merge algorithm (`CustomerQuoteLineMerger`)

- **Input:** a payload map with `AllLine`, a list of maps with `Product2Id`, `ProductName`, `Quantity`, `NetUnitPrice`, `NetTotalPrice` and `SortOrder`.
- **Output:** the same map with `MergedLine` (list) and `MergedLineCount`. `AllLine` is removed.
- **Merge key:** `Product2Id` (or `ProductName` if there's no Id) + `|` + `NetUnitPrice` rounded **HALF_UP to 4 decimals**. Four decimals rather than two because Customer per-unit prices are fractions of a cent. At two, $0.207 and $0.21 would wrongly merge.
- **Per row:** `Quantity` and `NetTotalPrice` are summed, and `LineCount` is incremented.
- **Order:** products by their first appearance on the quote (`SortOrder`), then price low to high within a product.
- **Money format:** `$` + thousands separators + 2 decimals, extended to 3 or 4 only when needed (`$9.00`, `$0.207`, `$0.1725`, `-$5.00`).
- **Output keys per row:** `ProductName`, `NetUnitPrice` (display), `Quantity` (plain string), `NetTotalPrice` (display), `LineCount`, plus `NetUnitPriceValue`, `QuantityValue` and `NetTotalPriceValue` (numbers).
- **Dual use:** it implements `Callable` (`call(action, {input, output})`), so it can also run as a data-mapper preprocessor directly on an `AllLine` payload. The Customer build doesn't use that path; it uses the stored-rows path below.

### 3. The sync service (`CustomerQuoteMergedLineService`)

- `rebuild(Set<Id> quoteIds)` queries every QuoteLineItem on those quotes, ordered by `SortOrder, Id`. It builds `Quote_Merged_Line__c` records through the merger, **deletes the quote's existing merged rows, and inserts the new ones**.
- `rebuildSafely(...)`, called from the trigger, wraps `rebuild` in a savepoint and only logs on failure, **so a merge bug can never block a quote save**.
- `rebuildInvocable(List<Id>)` is exposed as the flow action **"Rebuild Quote Merged Lines"**. Use it for backfills or to refresh before generating.
- `without sharing`, so rows rebuild correctly regardless of who edits the quote.
- **Dependency:** the product name is read from `QuoteLineItem.RLM_ProductName__c` first, falling back to `Product2.Name`. In an org without that custom field, remove it from the query and the name expression (two places).

### 4. The trigger (`CustomerQuoteMergedLineTrigger`)

`after insert, after update, after delete, after undelete` on QuoteLineItem. It collects the affected QuoteIds and calls `rebuildSafely`. On update it **skips** lines where none of Quantity, NetUnitPrice, NetTotalPrice, Product2Id or SortOrder changed. That matters because Revenue Cloud pricing updates quote lines constantly, so without the guard the rebuild would run on every touch.

Pricing writes NetUnitPrice and NetTotalPrice after the pricing step. Because those fields are in the change check, merged rows refresh automatically once a reprice finishes.

### 5. Data mappers, template, and launch

**Extract `CustomerMergedLinesExtract`** (Type Extract, JSON in and out):

| Seq | Object | Filter | Output path |
|---|---|---|---|
| 1 | `Quote` | `Id = Id` (from the input JSON) | `Quote` |
| 2 | `Quote_Merged_Line__c` | `Quote__c = Quote:Id` | `Quote:QML` |

Output mappings:
- `Quote:Id` → `QuoteId`
- `Quote:QuoteNumber` → `QuoteNumber`
- `Quote:GrandTotal` → `GrandTotal` (format Currency)
- `Quote:QML:Product_Name__c` → `MergedLine:ProductName`
- `Quote:QML:Quantity__c` → `MergedLine:Quantity`
- `Quote:QML:Line_Count__c` → `MergedLine:LineCount`
- `Quote:QML:Unit_Price_Display__c` → `MergedLine:NetUnitPrice`
- `Quote:QML:Total_Display__c` → `MergedLine:NetTotalPrice`
- `Quote:QML:Sort__c` → `MergedLine:Sort`

**Transform `CustomerMergedLinesTransform`** (Type Transform) passes each field straight through: `QuoteId`, `QuoteNumber`, `GrandTotal` and the five `MergedLine:*` fields. `Sort` is dropped, because row order already comes from record order.

**DocumentTemplate `Customer_Merged_Lines_Test`** (unique name `Customer_Merged_Lines_Test_1`):
- `type = MicrosoftWord`, `usageType = Revenue_Lifecycle_Management`, `documentGenerationMechanism = ServerSide`
- `tokenMappingType = JSON`, `tokenMappingMethodType = OmniDataTransform`
- `extractOmniDataTransformName = CustomerMergedLinesExtract`, `mapperOmniDataTransformName = CustomerMergedLinesTransform`
- `tokenList = QuoteNumber,GrandTotal,MergedLine:ProductName,MergedLine:Quantity,MergedLine:LineCount,MergedLine:NetUnitPrice,MergedLine:NetTotalPrice`
- `status = Active`, `isActive = true`

**Launch:** the Quote's **Create Proposal** quick action (`Quote.RLM_Create_Proposal`) runs the flow `RLM_Quote_Doc_Gen_wAttachments`. The flow lists DocumentTemplates with `UsageType = Revenue_Lifecycle_Management`, so a new template appears in its picker automatically. Its Apex action `RLM_DocumentGenerationCreate` inserts a `DocumentGenerationProcess` with these settings:
- `Type = GenerateAndConvert`
- `DocumentTemplateId` = the chosen template
- `DocumentInputType = DocumentTemplate`
- `DocGenApiVersionType = Advanced`
- `ReferenceObject` = the Quote Id
- `DataRaptorInput = {"Id": "<QuoteId>"}`

That last value is why the extract's first step filters `Id = Id`. The job produces a DOCX and a PDF attached to the quote.

## Prerequisites
- A Salesforce org connection with System Administrator access. Target org alias is in `$ORG` (see CLAUDE.md, Conventions).
- Revenue Cloud with Document Generation enabled, OmniStudio data mappers available, and the `RLM_Quote_Doc_Gen_wAttachments` flow (or any flow that inserts a `DocumentGenerationProcess` as described above).
- `QuoteLineItem.RLM_ProductName__c` (or remove it from the service, see component 3).

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion). Also check for name clashes:
```bash
sf data query -o "$ORG" --use-tooling-api -q "SELECT Name FROM ApexClass WHERE Name LIKE 'Customer%'"
sf data query -o "$ORG" --use-tooling-api -q "SELECT Name FROM ApexTrigger WHERE TableEnumOrId = 'QuoteLineItem'"
sf sobject describe -s Quote_Merged_Line__c -o "$ORG" --json | jq -r '.result.name'   # error = does not exist yet
```

## Build (new org or new object)

1. **Prerequisites.** Revenue Cloud with Document Generation enabled, OmniStudio data mappers available, and the `RLM_Quote_Doc_Gen_wAttachments` flow (or any flow that inserts a `DocumentGenerationProcess` as above).
2. **Rename (optional).** The files keep the Customer names so they deploy as-is. To rebrand, rename each class or trigger and its file together. Then update the three cross-references: the service calls `CustomerQuoteLineMerger.mergeLines`, the trigger calls `CustomerQuoteMergedLineService.rebuildSafely`, and the tests reference both.
3. **Check the product-name field.** Keep `RLM_ProductName__c` or remove it (see component 3).
4. **Deploy the object, Apex and trigger:**
   ```bash
   sf project deploy start --target-org "$ORG" \
     --source-dir force-app/main/default/objects/Quote_Merged_Line__c \
     --source-dir force-app/main/default/classes \
     --source-dir force-app/main/default/triggers \
     --test-level RunSpecifiedTests \
     --tests CustomerQuoteLineMergerTest --tests CustomerQuoteMergedLineServiceTest
   ```
   First copy the files into an SFDX project using the "Goes in" column of the file table at the end.
5. **Backfill existing quotes.** The trigger only fires on change, so run the invocable once:
   ```apex
   CustomerQuoteMergedLineService.rebuild(new Map<Id, Quote>([SELECT Id FROM Quote WHERE Status = 'Draft']).keySet());
   ```
6. **Deploy the data mappers.** If mappers or a template with the same names already exist, confirm with the user (AskUserQuestion) before overwriting or deactivating them. Put the two `.rpt-meta.xml` files in `force-app/main/default/omniDataTransforms/` and deploy them as `OmniDataTransform` metadata, or rebuild them in the Data Mapper designer from the tables above.
7. **Build the Word file and template.** Follow `word-template.md`. Upload it in Setup → Document Templates, or deploy a `DocumentTemplate` (`.dt` binary + `.dt-meta.xml`) with the token list and data-mapper names above, then activate it.
8. **Generate.** Open a quote → **Create Proposal** → pick the template → check the PDF.

## Adapting it

- **Different merge key.** Change one line in `mergeLines`: `String key = productKey + '|' + String.valueOf(price);`. For example, add a selling model or a date to keep those rows separate. Also add the new field to the service query and the raw map.
- **Price precision.** Change `setScale(4, ...)` in `mergeLines`, and the 2/3/4-dp logic in `money()`.
- **Orders or invoices.** Swap QuoteLineItem/Quote for OrderItem/Order in the service query, the trigger object and the lookup field, and point the extract at the new object. The merger class is object-agnostic.
- **Currency symbol.** `money()` hardcodes `$`. For multi-currency quotes, pass `CurrencyIsoCode` through and format per currency.
- **More columns.** Add a field to the object, set it in `buildRecords`, then add a mapping to both data mappers, the token list and the Word row.

## Verify

```sql
-- merged rows for a quote, in document order
SELECT Sort__c, Product_Name__c, Quantity__c, Line_Count__c, Unit_Price_Display__c, Total_Display__c
FROM Quote_Merged_Line__c WHERE Quote__c = '<QuoteId>' ORDER BY Sort__c

-- source lines to compare against (should sum to the same totals)
SELECT Product2.Name, Quantity, NetUnitPrice, NetTotalPrice FROM QuoteLineItem WHERE QuoteId = '<QuoteId>' ORDER BY SortOrder

-- generation jobs
SELECT Id, Type, Status, ReferenceObject, CreatedDate FROM DocumentGenerationProcess WHERE ReferenceObject = '<QuoteId>' ORDER BY CreatedDate DESC
```

Expected: `SUM(Total__c)` equals the sum of `NetTotalPrice` for the quote, `SUM(Line_Count__c)` equals the quote line count, and the same product appears on two rows only when its unit prices differ.

Worked example on quote 00000046. In the generated document, 22 lines became 8 rows. Rent Reporting appeared twice, at $0.207 × 1 and $0.25 × 3, and Homebody Rewards appeared twice, at $0.115 and $0.30. After more lines were added (Customer Core bundles), a later check showed 40 lines → 15 merged rows, with `SUM(Total__c)` = $82.30 = the sum of the quote's `NetTotalPrice`, and `SUM(Line_Count__c)` = 40. Both test classes pass (7 tests).

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) before deleting, deactivating or destructive deploys. Reverse of the build, including the Extension if you built it:
1. **Deactivate then delete the templates** (`Customer_Merged_Lines_Test`, and `Customer_Quote` if built; set `IsActive = false, Status = 'Draft'` first), then the mappers: `sf project delete source -m "DocumentTemplate:Customer_Merged_Lines_Test_1" -m "OmniDataTransform:CustomerMergedLinesExtract_1" -m "OmniDataTransform:CustomerMergedLinesTransform_1" -o "$ORG"` (Extension: also `Customer_Quote_1`, `CustomerQuoteExtract_1`, `CustomerQuoteTransform_1`).
2. **Delete the triggers first** (`CustomerQuoteMergedLineTrigger`, plus `CustomerDocGroupPropertyTrigger` and `CustomerDocQuoteLineGroupTrigger` if built), **then the classes** (`CustomerQuoteMergedLineService`, `CustomerQuoteLineMerger` and both tests), with `sf project delete source -m "ApexTrigger:..." -m "ApexClass:..." -o "$ORG"`. Production orgs may block this without a destructive-deploy test level.
3. **Delete the data, then the objects:** delete all `Quote_Merged_Line__c` (and `Quote_Doc_Group__c`) rows, then `sf project delete source -m "CustomObject:Quote_Merged_Line__c" -m "CustomObject:Quote_Doc_Group__c" -o "$ORG"`. This deletes the stored rows for good; they are rebuilt only by redeploying.
4. If you extended permission set `Customer_Quote_Merged_Lines`, remove the `Quote_Doc_Group__c` access entries first (retrieve, edit, deploy at `$API_VERSION`).
5. Cannot be undone: generated DOCX/PDF files already attached to quotes stay; delete them manually if wanted.

## Troubleshooting and background
Gotchas for this recipe (there is no `reference.md`):

1. **Unmapped tokens render blank, with no error.** Every `{{Token}}` in the Word file needs a matching output field from the data mappers. The Customer file contains `{{AccountName}}`, `{{BillingStreet}}`, `{{BillingCity}}`, `{{BillingState}}`, `{{BillingPostalCode}}`, `{{SalesRep}}`, `{{CreatedDate}}` and `{{ExpirationDate}}`, but the extract doesn't map them, so they print empty ("QUOTE CREATED:" with no date). To fix it, add extract mappings from `Quote:Account.Name`, `Quote:BillingStreet` and so on, add pass-throughs in the transform, and add the names to `tokenList`.
2. **`tokenList` must name every token,** using `MergedLine:Field` for fields inside the repeat block.
3. **Data mappers show `IsActive = false` but still work.** The template calls them by name. Don't change that to try to "fix" a generation problem.
4. **Merged rows are deleted and reinserted on every relevant line change.** Their Ids aren't stable, so never reference them from other records.
5. **The trigger never surfaces errors.** If merged rows look stale, run `CustomerQuoteMergedLineService.rebuild(...)` directly in anonymous Apex to see the exception, then check debug logs for `Quote merged line rebuild failed`.
6. **Quotes that existed before deployment** have no merged rows until a line changes. Backfill them (build step 5).
7. **Prices too close to merge correctly.** Lines that differ only beyond the fourth decimal merge into one row. This is intentional; adjust the scale if your pricing needs more.
8. **Order comes from record insert order** (`Sort__c` 1..n). The transform doesn't re-sort, so keep the extract's child query in default order or add an explicit sort on `Sort__c`.
9. **Revenue Cloud pricing timing.** Merged rows refresh when pricing writes NetUnitPrice and NetTotalPrice. If a document is generated mid-reprice, it can show the previous prices. Reprice first, then generate.

## Extension: a full customer quote (Customer_Quote)

The merged rows above can feed a complete, branded quote. In the Customer demo, a customer-supplied Word layout (`Customer_Quote.docx`) was combined with merged lines and a per-group appendix. The template was deployed and tested the same way as the *RLM Quote Document Template* recipe.

**Result:** Quote A (40 lines) became a 5-page quote with 15 summary rows. Quote B (150 lines, 11 multi-property groups) became 8 pages with 16 summary rows. Totals matched the quote exactly in both. See `example-output-summit-ridge.pdf`.

### What the document contains
| Section | Source |
|---|---|
| Company block, renewal terms | Constants in the Transform (`defaultValue` on items with no input) |
| Bill To | Quote Bill To fields + Account.Name |
| Prepared For | Quote.ContactId → Contact (Name, Title, Email, Phone) |
| Quote details | CreatedDate, ExpirationDate, `RLM_TermMonths__c` (Word adds "months"), Owner User.Name, Opportunity.Name |
| Pricing Summary by Product (`{{#mergedLine}}`) | `Quote_Merged_Line__c`: name, quantity, line count, `Total__c` (Currency format, cents) |
| Subtotal / Discount / Total | Quote.Subtotal, Transform formula `Subtotal - GrandTotal`, Quote.GrandTotal (Currency) |
| Terms | First line's BillingFrequency (extract `LIMIT 1`), `RLM_Payment_Terms__c`, renewal constant, Quote.Description |
| Appendix A (`{{#Group}}` with nested `{{#Line}}`) | `Quote_Doc_Group__c` (new) + QuoteLineItems filtered by `QuoteLineGroupId = Quote:DG:Quote_Line_Group_Id__c` |

### New pieces
| Piece | What it does |
|---|---|
| `Quote_Doc_Group__c` (10 fields, prefixed `Quote_Doc_Group__c.*` here) | One row per QuoteLineGroup. `Header_Label__c` is the one-line header ("test 1 · 492 units · Aspen Grove Apartments, Flatirons Commons"); it shows only the name when the group has no properties. `Units__c` sums `Property__c.Total_Units__c` over the group's `Group_Property__c` links. `Property_Names__c` holds the names sorted and comma-joined. `Total_Display__c` is the line total in cents. |
| `CustomerQuoteMergedLineService` (updated) | `rebuild()` now also rebuilds doc groups. `rebuildGroupsSafely()` is for the new triggers. `buildGroupRecords()` is pure and test-covered. `CustomerQuoteLineMerger.money()` is now public. |
| `CustomerDocGroupPropertyTrigger`, `CustomerDocQuoteLineGroupTrigger` | Rebuild doc groups when property links change or a group is added, renamed, re-sorted or deleted. Both are fail-safe. The existing line trigger covers line changes. |
| `CustomerQuoteExtract` / `CustomerQuoteTransform` | 9 query steps / 42 tokens. They're generated by `build_mappers.py` (fresh globalKeys every run). |
| `Customer_Quote_1.dt-meta.xml` + `Customer_Quote.docx` | Template definition and the prepared Word file. To deploy, rename the docx to `Customer_Quote_1.dt`. |
| Permission set `Customer_Quote_Merged_Lines` | Extended with object and field access for `Quote_Doc_Group__c`. New custom fields have no field-level security until granted, and SOQL fails with "No such column". |

### Preparing a customer Word file (`prep_docx.py`)
Customer-authored templates usually need these fixes before DocGen can use them:
1. **Rejoin split tokens.** Word had split every token into runs (`{{` / `mergedLine` / `}}`). The script merges the runs of each `{{…}}` into the first run and keeps its formatting.
2. **Remove literal `$` before amounts.** The mapper's `Currency` format already adds `$`, so leaving it in the layout prints `$$`.
3. **Single-line group header.** Merge the header row into one `gridSpan` cell holding `{{#Group}}{{GroupHeader}}`. The Group block can span three rows (header, `{{#Line}}` row, total row); the shipped RLM templates use the same pattern.
4. **Validate.** Every token is whole, `#`/`/` pairs balance, and there's no `${{`.

### Deploy and activate (same as the template recipe)
Deploy the mappers, then the template. Activate with Apex: mappers `IsActive = true`, then template `IsActive = true, Status = 'Active'`. To change an active template, set it to `Draft`, redeploy (this creates version N+1), and activate the new version. The old version ends up `Archived`. Test through **Create Proposal** and poll `DocumentGenerationProcess`.

### Lessons from the build
- **Formulas:** `formulaExpression` plus a hand-written RPN `formulaConverted` (`var:Subtotal var:GrandTotal -`) worked when deployed from metadata. Text formulas were avoided; the word "months" lives in the Word file instead.
- **Constants:** a Transform item with `inputFieldName` = the token name, `defaultValue` = the text and no matching input produces the constant.
- **Money precision:** merged-line display text keeps up to 4 decimals (right for unit prices, odd for totals). Summary amounts and group totals use cents. Appendix line prices use `Currency`, so $0.207 shows as $0.21.
- **No discount** prints `-$0.00`. Optional polish: add an `IF_has_discount` section, as in the template recipe.

## Files in this reference

All files are stored flat next to this guide. Copy each into an SFDX project as shown.

| File | Goes in | What |
|---|---|---|
| `recipe.md` | — | This guide |
| `word-template.md` | — | Building the Word file: repeat block, tokens, upload |
| `CustomerQuoteLineMerger.cls` (+ `-meta.xml`) | `classes/` | Merge algorithm |
| `CustomerQuoteLineMergerTest.cls` (+ meta) | `classes/` | 4 tests: 10 lines at 3 prices; same product across groups and ordering; rounding, single-map and empty input; money and number helpers |
| `CustomerQuoteMergedLineService.cls` (+ meta) | `classes/` | Sync service and invocable |
| `CustomerQuoteMergedLineServiceTest.cls` (+ meta) | `classes/` | 3 tests: record building, empty/no-line rebuild, trigger rebuild on line changes |
| `CustomerQuoteMergedLineTrigger.trigger` (+ meta) | `triggers/` | QuoteLineItem trigger |
| `Quote_Merged_Line__c.object-meta.xml` | `objects/Quote_Merged_Line__c/` | Object definition |
| `Line_Count__c`, `Product_Name__c`, `Product__c`, `Quantity__c`, `Quote__c`, `Sort__c`, `Total_Display__c`, `Total__c`, `Unit_Price_Display__c`, `Unit_Price__c` (`.field-meta.xml`) | `objects/Quote_Merged_Line__c/fields/` | The 10 fields |
| `CustomerMergedLinesExtract_1.rpt-meta.xml` | `omniDataTransforms/` | Extract data mapper |
| `CustomerMergedLinesTransform_1.rpt-meta.xml` | `omniDataTransforms/` | Transform data mapper |
| `Customer_Merged_Lines_Test_1.dt-meta.xml` | `documentTemplates/` | Template definition (the `.dt` Word binary isn't included; build it per `word-template.md`) |

All "Goes in" paths are relative to `force-app/main/default/`.

### Extension files (also stored flat)
| File | Goes in | What |
|---|---|---|
| `Quote_Doc_Group__c.object-meta.xml` | `objects/Quote_Doc_Group__c/` | Group summary object |
| `Quote_Doc_Group__c.<Field>.field-meta.xml` (10) | `objects/Quote_Doc_Group__c/fields/<Field>.field-meta.xml` (drop the prefix) | Its fields |
| `CustomerDocGroupPropertyTrigger.trigger`, `CustomerDocQuoteLineGroupTrigger.trigger` (+ meta) | `triggers/` | Rebuild triggers |
| `CustomerQuoteExtract_1.rpt-meta.xml`, `CustomerQuoteTransform_1.rpt-meta.xml` | `omniDataTransforms/` | Customer quote data mappers |
| `Customer_Quote_1.dt-meta.xml` + `Customer_Quote.docx` | `documentTemplates/` (docx renamed to `Customer_Quote_1.dt`) | Customer quote template |
| `prep_docx.py`, `build_mappers.py` | scratch folder (save as `.py`, run with `python3 -I`) | Word preparation and mapper generator |
| `example-output-summit-ridge.pdf` | — | Generated example |

