---
name: rc-52-sow-writer
description: "Use when a Quote needs a Statement of Work tab with 12 sections and AI drafting via Prompt Builder, plus SOW document generation. Not for the quote proposal (RC-50)."
---

# SOW Writer & SOW Document (Quote Statement of Work with AI)

## Overview
Installs the statement-of-work tooling built for the source Revenue Cloud demos:

- **SOW Document**: a "Statement of Work" tab on the Quote with 12 sections.
  - Narrative sections are rich text, each with AI drafting through Prompt Builder.
  - Generated sections are built from the quote lines: overview facts, scope by solution area using the product's SOW Scope, labor and rate cards, partner-delivered scope, managed services with tier SLAs, bill of materials and pricing summary.
  - Saving writes one SOW Section record per quote section and assembles `Quote.SOW_Body__c`. Export PDF files the PDF on the quote.
- **SOW Writer**: a single rich-text editor for `Quote.SOW_Body__c` with insertable templates, `[Label]` merge tokens, Save and Export PDF.
- **Field AI SOW**: an Einstein field-completion prompt on `Quote.SOW_Body__c` that writes a full detailed SOW from the quote header, Project Context and labor lines. A quote trigger compacts the saved HTML.
- **Configuration**: 26 SOW templates (Field set and Standard set), 8 merge tokens and 12 section definitions.

The source org verified the package on 2026-12-10: check-only deploy clean, 23/23 tests passing, coverage 82–100%.

### Files in this recipe
| File | Content |
|---|---|
| `sow-metadata-bundle.json` | All 87 source files (Apex, LWCs, trigger, objects/fields, custom metadata, prompt templates, permission set, tab, `package.xml`, `sfdx-project.json`), packed as `{path: content}`. Unpack in Step 2. |
| `sow-templates.json` | 26 `SOW_Template__c` records, in tree-import format |
| `sow-merge-fields.json` | 8 `SOW_Merge_Field__c` records, in tree-import format |

## Prerequisites

### Required Connections
- Salesforce org (target org `$ORG`) with System Administrator access. Alias below: `$ORG`.

### Other Requirements
- Revenue Cloud quotes (Quote, QuoteLineItem; product catalogs and line attributes for the generated sections).
- **Einstein generative AI and Prompt Builder enabled.** Both prompt templates use the default OpenAI GPT-4o mini model. Without them, the metadata deploys, but AI Draft and the field completion return errors.
- Optional base Revenue Cloud quote fields, read only if present: `Quote.RLM_Payment_Terms__c`, `Quote.RLM_Prepared_By__c`, `Quote.RLM_TermMonths__c`. They are included in the bundle; drop them from the deploy if the target org already has them with different definitions.
- `python3` and the Salesforce CLI in the workspace.
- Use the `sf-metadata` skill for deploy patterns and `browser automation (Claude in Chrome or the Playwright MCP)` for the page-layout step.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Pre-flight checks
```bash
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT Name FROM ApexClass WHERE Name IN ('SowWriterController','SowDocumentController','SowQuoteFacts','SowLaborHtml','SowLaborLines')"
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT Name, TableEnumOrId FROM ApexTrigger WHERE TableEnumOrId = 'Quote'"
sf sobject describe --sobject Quote --target-org "$ORG" --json | jq -r '.result.fields[] | select(.name|test("SOW_Body__c|Project_Context__c|RLM_Payment_Terms__c|RLM_Prepared_By__c|RLM_TermMonths__c")) | .name+" "+.type'
sf org list metadata --metadata-type GenAiPromptTemplate --target-org "$ORG" --json | jq -r '.result[].fullName' | grep -i -E "sow|statement" || true
```
Ask the user (AskUserQuestion) if any of these already exist with different content: the classes, a Quote trigger that also edits `SOW_Body__c`, the fields, or the prompts. Deploying overwrites same-named components.

### Step 2: Unpack the metadata into a project folder
Copy `sow-metadata-bundle.json` from the recipe folder (e.g. `.claude/skills/rc-52-sow-writer/`) into a new empty working folder, then:
```bash
mkdir -p ~/sow-build && cd ~/sow-build
cp .claude/skills/rc-52-sow-writer/sow-metadata-bundle.json .
python3 -I -c "
import json,os
b=json.load(open('sow-metadata-bundle.json'))['files']
for p,c in b.items():
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p,'w',encoding='utf-8').write(c)
print('unpacked',len(b),'files')"
find force-app -type f | wc -l   # expect 85
```

### Step 3: Validate, then deploy
```bash
sf project deploy start --dry-run --source-dir force-app --target-org "$ORG" --test-level RunSpecifiedTests --tests SowWriterControllerTest --tests SowDocumentControllerTest --tests SowLaborHtmlTest --tests SowLaborLinesTest --wait 30
sf project deploy start --source-dir force-app --target-org "$ORG" --test-level RunSpecifiedTests --tests SowWriterControllerTest --tests SowDocumentControllerTest --tests SowLaborHtmlTest --tests SowLaborLinesTest --wait 30
```
If the single deploy fails on dependency order, deploy in this sequence:
1. `force-app/main/default/objects`, then `customMetadata`.
2. `classes`, `triggers` and `lwc`.
3. `genAiPromptTemplates`.
4. `permissionsets` and `tabs`.

Confirm the results:
```bash
sf apex run test --target-org "$ORG" --class-names SowWriterControllerTest --class-names SowDocumentControllerTest --class-names SowLaborHtmlTest --class-names SowLaborLinesTest --result-format human --wait 15
```
Expect 23 passing tests.

### Step 4: Grant access
```bash
sf org assign permset --name SOW_Writer --target-org "$ORG"            # current user
# other demo users: add --on-behalf-of user@example.com
```
Users also need the standard Prompt Builder / Einstein generative AI user permission set to run AI Draft.

### Step 5: Load templates and merge fields
```bash
cp .claude/skills/rc-52-sow-writer/sow-templates.json .claude/skills/rc-52-sow-writer/sow-merge-fields.json .
sf data import tree --files sow-templates.json --target-org "$ORG"
sf data import tree --files sow-merge-fields.json --target-org "$ORG"
sf data query --target-org "$ORG" -q "SELECT Template_Set__c, COUNT(Id) n FROM SOW_Template__c GROUP BY Template_Set__c"   # Field 12, Standard 14
```
Query first if re-running; importing twice creates duplicates. A merge token resolves `[Name]` in template text to the quote field path in `Quote_Field__c`. Relationship paths like `QuoteAccount.Name` are supported.

### Step 6: Add the "Statement of Work" tab to the Quote page
Use App Builder, with `browser automation (Claude in Chrome or the Playwright MCP)`:
1. Open the Quote record page in use (`SELECT DeveloperName FROM FlexiPage WHERE EntityDefinitionId='Quote'`).
2. Add a tab named **Statement of Work** to the main tab set.
3. Drag the custom component **SOW Document** into it.
4. Save and activate.

This edits an existing page: confirm with the user (AskUserQuestion) before saving or redeploying it, and back up the retrieved page first.

Alternatively, retrieve the page, add a `flexipage:tab` (title "Statement of Work") whose body facet contains `<componentName>sowDocument</componentName>`, and redeploy.

Optional:
- **SOW Writer:** add **SOW Writer** to the page for the field-completion flow, e.g. in its own tab or with a visibility filter.
- **Field AI SOW:** in the target org, open Prompt Builder and confirm `Field_Statement_of_Work` is active. Reps use the Einstein sparkle on the Statement of Work field (edit mode) to generate the SOW.

### Step 7: Adapt to the new demo (if it is not the source demo)
The generated sections in `SowQuoteFacts.cls` use the source demo constants:
- `CATALOG_CODE = 'DEMO-CAT'`
- Line attribute codes `DEMO_SERVICE_TIER`, `DEMO_START_TIME`, `DEMO_TIME_ZONE`, `DEMO_DELIVERY_PARTNER`, `DEMO_DISTRIBUTOR`
- `AREA_ORDER` solution areas
- Category codes `DEMOCAT-PROCURE*` and `DEMOCAT-RESOURCES-*`
- Partner SKUs that start with `P-`

The tool still works on any catalog. Lines fall under "Additional Services", labor is detected by product family `Labor`, and recurring lines go to Managed Services. For a polished demo:
- Edit those constants to the new catalog and attribute codes, then redeploy (tests use their own data).
- Edit the `SOW_Section_Draft` prompt text: replace the source company voice and service list with the new company.
- Fill `Product2.SOW_Scope__c` on the demo's service products; it is the text used in the Scope of Work section.
- Adjust the Standard template bodies (and the TIER:* SLA templates) to the new company's language.

## Verify
1. Open a quote with several lines and go to **Statement of Work**. Twelve sections load. Generated sections show tables; narrative sections show template text with merge tokens filled (customer name, quote number).
2. Click AI draft on Executive Summary. HTML text returns within a few seconds.
3. Click **Save**:
   ```bash
   sf data query --target-org "$ORG" -q "SELECT COUNT() FROM SOW_Section__c WHERE Quote__c='{{QUOTE_ID}}'"   # 12
   sf data query --target-org "$ORG" -q "SELECT SOW_Body__c FROM Quote WHERE Id='{{QUOTE_ID}}'"            # starts with <h1>Statement of Work</h1>
   ```
4. Click **Export PDF**. A new PDF appears in the quote's Files.
5. (Field) In edit mode on Statement of Work, run the Einstein generation. A detailed SOW with a labor table appears.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) before deleting or deactivating. Reverse of the build:
1. **Remove the tab and components** from the Quote record page (retrieve it, delete the `flexipage:tab` / `sowDocument` / SOW Writer entries, deploy at `$API_VERSION`). Restore your Step 6 backup if you made one.
2. **Unassign access:** `sf org unassign permset --name SOW_Writer -o "$ORG"` (add `--on-behalf-of` for other users).
3. **Delete the loaded data** (the Step 5 tree-import records): `SELECT Id FROM SOW_Template__c`, `SOW_Merge_Field__c` and `SOW_Section__c` (created when quotes were saved), then `sf data delete bulk -o "$ORG"` per object. Only do this if the org had none before.
4. **Delete the metadata:** from `~/sow-build`, `sf project delete source --source-dir force-app -o "$ORG"` (or `-m` per component: classes, trigger, LWCs, prompt templates, permission set, tab, custom metadata, objects and fields). Delete the Quote trigger and anything referencing `SOW_Body__c` first. Don't remove `RLM_Payment_Terms__c`, `RLM_Prepared_By__c` or `RLM_TermMonths__c` if the org already had them.
5. Cannot be undone: `Quote.SOW_Body__c` text and PDFs filed on quotes by Export PDF are lost or stay as files; delete the files manually if wanted. Deleting a field moves it to the recycle bin for 15 days.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
