# rc-50-quote-document-template: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Version history
- **v3 (Dec 2026):** two-stage design; golden assets from the source demo org; `check_template.py`, `brand_clone.py`; spec `proposal.template` replaces `proposal.clone`.
- v2: cross-org clone and rebrand of any template (Appendix A).

---

# Appendix A: legacy cross-org clone flow (v2)
Use this only to copy a template that is **not** QB_Customer_Quote from another org. Its activation (Step 5), version swap (Step 6), demo data (Step 7) and Create Proposal / PDF steps (Step 8) also apply to v3.

### A. Steps

#### Step 0: Discover (read-only, both orgs)
```bash
# Source: find the template; note the ACTIVE version and its two mapper names
sf data query -o {{SOURCE_ORG}} -q "SELECT Id, Name, VersionNumber, IsActive, Status, Type, UsageType, TokenMappingType, TokenMappingMethodType, DocumentGenerationMechanism, ExtractOmniDataTransformName, MapperOmniDataTransformName FROM DocumentTemplate WHERE Name LIKE '{{SOURCE_TEMPLATE}}%'"
sf org list metadata -m DocumentTemplate -o {{SOURCE_ORG}} --json | python3 -I -c "import json,sys;[print(r['fullName']) for r in json.load(sys.stdin)['result']]"
sf org list metadata -m OmniDataTransform -o {{SOURCE_ORG}} --json | python3 -I -c "import json,sys;[print(r['fullName']) for r in json.load(sys.stdin)['result']]"
# Target: collisions must be 0
sf org list metadata -m OmniDataTransform -o "$ORG" --json | python3 -I -c "import json,sys;print([r['fullName'] for r in json.load(sys.stdin)['result'] if r['fullName'].startswith('{{TARGET_PREFIX}}')])"
sf data query -o "$ORG" -q "SELECT COUNT() FROM DocumentTemplate WHERE Name='{{TARGET_TEMPLATE}}'"
```
- Metadata full names carry a version suffix: `SRC_Customer_Quote_1`, `SRCCustomerQuoteExtract_1`. Ignore `...Copy<digits>_1` mappers and draft versions; retrieve the **active** version.
- `DocumentTemplate` has no `TargetObject` column; use `TargetTokenObject`. Describe the object if a column is rejected.

#### Step 0b (no source org): reuse a shipped template
Shipped RLM templates (for example `RLM_Sales_Proposal_Document`, `RLM_QuoteProposal`) are already active, and Create Proposal lists them. To brand one, retrieve it plus **the mappers it actually names**. Read them from the template; don't assume them:
```bash
sf data query -o "$ORG" -q "SELECT Name, ExtractOmniDataTransformName, MapperOmniDataTransformName, Status FROM DocumentTemplate WHERE Name LIKE 'RLM%' AND IsActive = true"
```
In QuantumBit orgs, `RLM_QuoteProposal` uses `RLMQuoteExtractBasic` / `RLMQuoteTransformBasic`; only `RLM_Sales_Proposal_Document` uses `RLMQuoteProposalExtract` / `RLMQuoteProposalTransform`. The shipped mappers are often **inactive** (all four were, in a Dec 2026 run). The shipped template still generates, but activate your cloned mappers in Step 5. Then continue from Step 1 with source = target org. Clone it; never edit the shipped template in place.

#### Step 1: Retrieve the source into an isolated project
```bash
mkdir -p {{WORK}}/src/force-app && cd {{WORK}}/src
printf '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"%s"}' "$API_VERSION" > sfdx-project.json
sf project retrieve start -o {{SOURCE_ORG}} -m "DocumentTemplate:{{SOURCE_TEMPLATE}}_{{SOURCE_VERSION}}" -m "OmniDataTransform:{{SOURCE_EXTRACT}}_1" -m "OmniDataTransform:{{SOURCE_TRANSFORM}}_1"
```
You get `documentTemplates/<T>_1.dt` (the .docx binary), `<T>_1.dt-meta.xml` (token list, mapper names, usage type) and two `omniDataTransforms/*.rpt-meta.xml` files.

#### Step 2: Check every field the extract reads exists in the target
Parse the extract items (`inputObjectName`, `inputFieldName`, `filterValue`) and list the objects and fields. For the source/target template they are:

| Object | Fields |
|---|---|
| Quote | Id, AccountId, PartnerAccountId, Discount, GrandTotal, QuoteNumber, ExpirationDate, CreatedDate |
| QuoteLineItem | QuoteId, QuoteLineGroupId, SortOrder, Discount, ListPrice, NetUnitPrice, NetTotalPrice, Quantity, PartnerDiscountPercent, ParentQuoteLineItemId, **RLM_ProductName__c** |
| QuoteLineGroup | QuoteId, Name, SortOrder, SummarySubtotal, StartDate (groups named like 'Schedule' are filtered out) |
| QuoteLineRelationship | MainQuoteLineId, AssociatedQuoteLineId |
| QuoteClause | QuoteId, Name, ClauseContent, CreatedDate |
| Account | Name, Type, BillingStreet, BillingCity, BillingState, BillingPostalCode |

```bash
for o in Quote QuoteLineItem QuoteLineGroup QuoteLineRelationship QuoteClause Account; do sf sobject describe -s $o -o "$ORG" --json > /tmp/d_$o.json; done
# then python: compare each object's field names against the table above; any MISSING field = stop and ask (create it, or remove the mapper item and its token)
```

#### Step 3: Rename into a target project (new global keys)
```bash
mkdir -p {{WORK}}/ac/force-app/main/default/{documentTemplates,omniDataTransforms}
# copy + rename files: <SOURCE_TEMPLATE>_1.dt -> {{TARGET_TEMPLATE}}_1.dt (+ -meta.xml), <SOURCE_EXTRACT>_1.rpt-meta.xml -> {{TARGET_EXTRACT}}_1.rpt-meta.xml, same for transform
```
```python
# python3 -I rename.py <target default dir>
import sys, re, uuid, glob
d = sys.argv[1]
RENAME = {"{{SOURCE_EXTRACT}}": "{{TARGET_EXTRACT}}", "{{SOURCE_TRANSFORM}}": "{{TARGET_TRANSFORM}}", "{{SOURCE_TEMPLATE}}": "{{TARGET_TEMPLATE}}"}
for f in glob.glob(d + '/omniDataTransforms/*.xml') + glob.glob(d + '/documentTemplates/*.xml'):
    x = open(f).read()
    for a, b in RENAME.items(): x = x.replace(a, b)
    x = re.sub(r'<globalKey>[^<]+</globalKey>', lambda m: f'<globalKey>{uuid.uuid4()}</globalKey>', x)   # never reuse source keys
    open(f, 'w').write(x)
```
Do not touch the token list, formulas or field paths.

#### Step 4: Rebrand the Word file (python, no Word needed)
1. **Inventory first.** List `word/media/*` and their use (`word/_rels/*.rels` → `r:embed`). Count colour hex values across `word/*.xml` (`w:color`, `w:fill`, `srgbClr`) to find the accent and light shading. Grep for the source brand name, which also appears in image `descr` alt text. In the source template: `image2.png` = header logo (200×200, anchored), `image1/3.png` = orange icons, `#FB5F27` accent, `#FFE1D6` shading. The header divider is theme `accent1` (`#4F81BD`) in `word/theme/theme1.xml`.
2. **Logo.** The header slot is square, but customer logos are usually wide. Make a **light** version: dark-background pixels become transparent, white wordmark becomes dark `#1A1A1A`, and the brand-colour pixels stay. Crop it to the bounding box, then in `word/header1.xml`:
   - set `<wp:extent>` and `<a:ext>` to height `365760` EMU (0.4 in), with width = height × logo aspect ratio
   - because the anchor's `posOffset` is the **left** edge, shift `positionH posOffset` left by `(newCx - oldCx)` and `positionV posOffset` down by `(oldCy - newCy)/2`, otherwise the logo is clipped at the page edge
   - replace the old brand name in `descr`
3. **Icons.** Recolour pixels where `r > g + 40` to the brand colour, keeping alpha.
4. **Colours.** Replace the accent and shading hex values in every `word/*.xml`, and set theme `<a:accent1><a:srgbClr val=...>` to the brand colour. Hex values also hide in **VML attributes** (`strokecolor="#173a67"`, `fillcolor="#…"`, `color="#…"`) and appear with or without `#` and in any case. Use a case-insensitive pattern that covers all of them, e.g. `re.sub(r'(?i)(#?)173a67', r'\g<1>0176D3', xml)`, and recount afterwards.
5. Re-zip with the original entry order (`zipfile`, `ZIP_DEFLATED`, write each `ZipInfo` back). Validate with `python-docx` (`docx.Document(path)`) and confirm 0 occurrences of the old colours and brand name.

```python
# core of the rebrand (example values)
import zipfile, io, re
from PIL import Image
BRAND = (0x1F, 0x6F, 0xEB)
def light_logo(path, scale=4):
    L = Image.open(path).convert('RGBA'); L = L.resize((L.width*scale, L.height*scale), Image.LANCZOS); p = L.load()
    for y in range(L.height):
        for x in range(L.width):
            r, g, b, a = p[x, y]; mx = max(r, g, b)
            p[x, y] = (*BRAND, mx) if mx - min(r, g, b) > 60 else (0x1A, 0x1A, 0x1A, mx)
    L = L.crop(L.getbbox()); o = io.BytesIO(); L.save(o, 'PNG'); return o.getvalue(), L.size
```

#### Step 5: Deploy, then activate (data mappers first)
```bash
cd {{WORK}}/ac
sf project deploy start -o "$ORG" -d force-app/main/default/omniDataTransforms
sf project deploy start -o "$ORG" -d force-app/main/default/documentTemplates
```
Both deploy **inactive**, and the template deploys as `Draft`, even though the meta says `isActive true`. A template status of `Inactive` is invalid; an unactivated template is `IsActive = false, Status = 'Draft'`. Activate them with anonymous Apex:
```apex
List<OmniDataTransform> m = [SELECT Id FROM OmniDataTransform WHERE Name IN ('{{TARGET_EXTRACT}}','{{TARGET_TRANSFORM}}')];
for (OmniDataTransform x : m) x.IsActive = true; update m;
DocumentTemplate t = [SELECT Id FROM DocumentTemplate WHERE Name = '{{TARGET_TEMPLATE}}' ORDER BY VersionNumber DESC LIMIT 1];
t.IsActive = true; t.Status = 'Active'; update t;
```
Check that the file sits in a **content library**, so non-admins can generate. `ContentDocumentLink.LinkedEntity.Type` should be `058` (a library), the same as the shipped templates:
```bash
sf data query -o "$ORG" -q "SELECT LinkedEntity.Type, Visibility FROM ContentDocumentLink WHERE ContentDocumentId IN (SELECT ContentDocumentId FROM DocumentTemplateContentDoc WHERE DocumentTemplate.Name='{{TARGET_TEMPLATE}}')"
```

#### Step 6: Re-deploying after a change creates a NEW version
An active template can't be edited, so set it to `IsActive=false, Status='Draft'` first, then redeploy. The redeploy creates **version N+1 as Draft**, while version N keeps the old file. Then swap:
```apex
List<DocumentTemplate> ts = [SELECT Id, VersionNumber FROM DocumentTemplate WHERE Name='{{TARGET_TEMPLATE}}' ORDER BY VersionNumber];
DocumentTemplate prev = ts[ts.size()-2], cur = ts[ts.size()-1];
prev.IsActive = false; prev.Status = 'Draft'; update prev;   // 'Inactive' is NOT a valid Status; the platform archives it
cur.IsActive = true;  cur.Status = 'Active'; update cur;
```
Expect the previous version to end as `Archived`.

#### Step 7: Prepare demo data so every block renders
- **Partner block** (`IF_Partner`): set `Quote.PartnerAccountId` to an existing Partner account (Type Partner, IsPartner true). This doesn't affect pricing or approvals.
- **Expiration Date** in the header: set `Quote.ExpirationDate`.
- **Special terms** (`Clause`): add `QuoteClause` rows if you want to show them.
- **Grouped layout** (`IF_HasGroups`): quotes with QuoteLineGroups (for example yearly ramp groups from a guided quote) render one section per group. Quotes without groups use the flat layout.

#### Step 8: Test through Create Proposal (browser)
The OmniStudio Apex namespace (`omnistudio.DRGlobal`) isn't available on the standard runtime, so test the way a rep would:
1. Open `/lightning/r/Quote/<QuoteId>/view` → **Create Proposal** → the **Document Template** combobox → choose `{{TARGET_TEMPLATE}}` → **Next**.
2. Poll the generation request; the first run took about 2–3 minutes and later ones about 30–60 s:
```bash
sf data query -o "$ORG" -q "SELECT Id, Status, ResponseText FROM DocumentGenerationProcess ORDER BY CreatedDate DESC LIMIT 1"
# Status InProgress -> Success; ResponseText = "<docx ContentVersionId>,<pdf ContentVersionId>"
```
3. **Download the PDF.** Direct REST download of `VersionData` is blocked through the proxy (403), and a text download corrupts the binary. Pull it base64-encoded through Apex debug output in 20,000-char chunks, then decode. Note that the log HTML-escapes `|` as `&#124;`:
```apex
ContentVersion v = [SELECT VersionData FROM ContentVersion WHERE Id = '<pdf ContentVersionId>'];
String s = EncodingUtil.base64Encode(v.VersionData);
Integer n = 0; for (Integer i = 0; i < s.length(); i += 20000) { System.debug('B64|' + n + '|' + s.substring(i, Math.min(i + 20000, s.length()))); n++; }
System.debug('B64END|' + n);
```
```python
# python3 -I: run the apex with --json, then
l = json.load(open('/tmp/b64.json'))['result']['logs'].replace('&#124;', '|')
parts = {int(m.group(1)): m.group(2) for m in re.finditer(r'B64\|(\d+)\|([A-Za-z0-9+/=]+)', l)}
open(out, 'wb').write(base64.b64decode(''.join(parts[i] for i in sorted(parts))))
```
4. Read the PDF and check the items in Verification. If something is off (logo clipped, wrong colour, blank field), fix it in the work copy and redo Steps 6 and 8.
5. Test on two quotes: a simple quote with a partner, and a bundle quote with groups. Generated files attach to the quote; tell the owner of any quote you didn't create.

### Verification
- `OmniDataTransform` rows for both target mappers have `IsActive = true`.
- `DocumentTemplate {{TARGET_TEMPLATE}}`: exactly one version `Active`, `UsageType = Revenue_Lifecycle_Management`, with the target mapper names.
- The template appears in the Create Proposal **Document Template** list.
- `DocumentGenerationProcess.Status = Success` with two ContentVersion ids (docx and pdf).
- The PDF shows:
  - the customer logo, fully visible
  - brand colours, with no source colours left
  - customer name and address
  - the Partner block when PartnerAccountId is set
  - Discount % and Grand Total equal to the quote
  - one row per quote line, with bundle children indented ("—") under the parent and included entitlements at $0
  - group sections when QuoteLineGroups exist
  - no literal `{{…}}` tokens
- Reference results from the source run: a partner quote at 65% ($13,125) and a 3-year bundle ramp quote ($135,459) matched their quotes exactly.

### Troubleshooting

#### Issue: Deployed template and mappers are inactive / template is Draft
**Cause:** The deploy ignores `isActive`/`status` for these records.
**Fix:** Activate them with Apex (Step 5), mappers first.

#### Issue: After redeploying, the old document still generates
**Cause:** The redeploy created version N+1 as Draft, and version N is still active.
**Fix:** Swap versions (Step 6).

#### Issue: `bad value for restricted picklist field: Inactive` on DocumentTemplate.Status
**Fix:** Use `Status='Draft'` with `IsActive=false`. The platform archives the old version.

#### Issue: Logo cut off at the right edge of the header
**Cause:** A wider extent grows rightwards from an anchor positioned for a narrow square.
**Fix:** Shift `positionH posOffset` left by the width increase (Step 4.2).

#### Issue: A divider or line keeps the old colour
**Cause:** It uses a theme colour (`accent1`), not a hex in document.xml.
**Fix:** Change `<a:accent1>` in `word/theme/theme1.xml`.

#### Issue: Discount tile shows a negative % (for example -5.399%)
**Cause:** The template prints `Quote.Discount`. Level/ramp uplifts make it negative.
**Fix:** Present it as is, or change the transform formulas `IF_has_discount` / `IF_no_discount` to test `QDiscount > 0` instead of `ISNOTBLANK(QDiscount)`.

#### Issue: `omnistudio.DRGlobal` compile error when testing the mappers from Apex
**Cause:** Standard OmniStudio runtime, with no managed namespace.
**Fix:** Test through Create Proposal (Step 8).

#### Issue: PDF download returns 403, or the PDF is corrupt
**Fix:** Use the base64-through-Apex method (Step 8.3).

#### Issue: Expiration Date or Partner blank in the PDF
**Cause:** No data on the quote. The tokens are fine.
**Fix:** Step 7.

### Notes
- Naming: `<PREFIX>_Customer_Quote` for the template, and `<PREFIX>CustomerQuoteExtract` / `<PREFIX>CustomerQuoteTransform` for the mappers (no underscore, matching the source convention).
- The source org is only retrieved from. Record the source template version you copied.
- This template's useful patterns are its conditional sections (`IF_Partner`, `IF_HasGroups`/`IF_no_Groups`, `IF_Parent`, `IF_has_discount`). They are driven by Transform formulas such as `IF(ISNOTBLANK(PartnerName),true,false)`, so the Word file needs no logic.
- Rollback: deactivate and delete the template (all versions) and both mappers. Clear any demo data you set (PartnerAccountId, ExpirationDate). Delete generated files from the test quotes.
- Related: the Revenue Cloud Demo Orchestrator (step A3-proposal, mode `clone`) and its branding pattern (logo and colours).
