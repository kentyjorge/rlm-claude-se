---
name: rc-70-admin-demo-call-guide
description: "Use when producing a Word call guide (talk track, click path, real demo records) for a Revenue Cloud admin or technical demo of a specific org."
---

# Revenue Cloud Admin Demo Call Guide

## Overview
This recipe produces a Word **call guide** for a customer admin or technical demo of Revenue Cloud (RLM) in a specific org. It covers the standard setup and lifecycle topics, plus the customer's custom components. Use it when a presenter needs, for each topic:

- a **talk track** (what to say);
- a **click path** with real demo records;
- an **under-the-hood** table (objects, flows, Apex, APIs).

It also answers deep-dive questions such as "how does our custom UI call pricing?" or "which flows and APIs run amendments?".

The work is read-only research followed by document generation. **The org is not changed.**

**Worked example:** a 15-page guide for the original customer build. Its PDF and full spec are customer-specific and kept in git-ignored `private/rc-70-admin-demo-call-guide/` (`demo-guide-spec.example.json`). Without them, start from the structure in section "Spec" below and your own research.

## Prerequisites

### Required connections
- A Salesforce org connection  for the customer's Revenue Cloud org. Read access to metadata and data is enough. In commands below it is `$ORG`.

### Other requirements
- `python3` with `python-docx`, `pypdf`; LibreOffice (`soffice`), `pdftoppm` (poppler). Check with:
  ```bash
  python3 -c "import docx, pypdf; print('ok')"; which soffice pdftoppm
  ```
- Local copies of the customer's custom Apex/LWC source, if any (`{{CUSTOM_CODE_DIRS}}`). If you don't have them, retrieve the classes and LWCs from the org into your own folder.
- Use the **docx** skill for Word conventions if needed, and the `sf-metadata` skill for retrieve patterns.

### Placeholders
| Placeholder | Meaning | Customer example |
|---|---|---|
| `{{CUSTOMER}}` | Customer name | Customer |
| `{{TOPICS}}` | Ordered topic list from the user | catalogs, categories, product setup, bundle structure, pricing, price schedules, pricing procedure, asset creation, amendment flow, asset update |
| `{{CUSTOM_QUESTIONS}}` | The user's deep-dive questions | custom UI pricing; amendments/renewals + custom grouping; property/group objects; Browse Catalog flow |
| `{{CATALOG_ID}}` | Customer catalog Id | 0ZSgK000000IR1lWAG |
| `{{APP_NAME}}` | App where the custom record pages are assigned | Revenue Cloud |
| `{{QUOTE_FLEXIPAGE}}` | Quote record page | RLM_Quote_Record_Page |
| `{{OUT_DIR}}` | Your research folder | .demo/demo-research |
| `{{WORK_DIR}}` | Your build folder | .demo/demoguide |

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Scope with the user
Ask with AskUserQuestion before doing any research:
1. **Format**: Word doc (recommended), Markdown, or both.
2. **Section style**: talk track + click path + tech notes (recommended), tech reference only, or talk track only.
3. **Demo records**: should the guide name specific records? (Recommended: yes.)

Confirm `{{TOPICS}}` (in order) and `{{CUSTOM_QUESTIONS}}` from the user's message. Reply with a short opinion: the order should follow setup → pricing → lifecycle, and each deep-dive question becomes an appendix linked from its topic.

### Step 2: Quick discovery (yourself)
```bash
# Quick actions on lifecycle objects (custom buttons show up here)
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName, MasterLabel, SobjectType, Type FROM QuickActionDefinition WHERE SobjectType IN ('Quote','Opportunity','Contract','Asset')"

# Quote page dynamic actions + components (standard actions like BrowseCatalog only appear here)
rm -rf {{OUT_DIR}}/qpage && sf project retrieve start -m "FlexiPage:{{QUOTE_FLEXIPAGE}}" --target-org "$ORG" --target-metadata-dir {{OUT_DIR}}/qpage --unzip
F=$(find {{OUT_DIR}}/qpage -name "*.flexipage"); grep -n "<value>\|<componentName>" $F

# Active flows, written to a file first (large orgs break pipes), then filtered
sf data query --target-org "$ORG" -q "SELECT ApiName, Label, ProcessType, TriggerType, TriggerObjectOrEventLabel FROM FlowDefinitionView WHERE IsActive = true" --json > {{OUT_DIR}}/flows.json
python3 - <<'EOF'
import json, re
for r in json.load(open('{{OUT_DIR}}/flows.json'))['result']['records']:
    s = r['ApiName'] + ' ' + r['Label']
    if re.search(r'RLM|Amend|Renew|Quote|Contract|Discover|Catalog|Product|Pric|Order|Asset', s, re.I):
        print(r['ApiName'], '|', r['Label'], '|', r['ProcessType'], '|', r['TriggerType'], '|', r.get('TriggerObjectOrEventLabel'))
EOF
```
Add the customer's prefix (e.g. `ENT_`) to the regex. Exclude unrelated industry flows (Field Service, FSC, Health, etc.).

### Step 3: Parallel research
Fill the placeholders in `research-briefs.md`, then:
- Spawn **three background research agents** with Briefs **A** (catalog, pricing, custom objects), **B** (lifecycle) and **C** (Browse Catalog). Send them in one message so they run at the same time. Each brief is read-only and writes only to its own `{{OUT_DIR}}` subfolder.
- While they run, do **Brief D** yourself (custom UI → pricing trace).
- Don't guess or predict agent results; wait for the completion notifications.

### Step 4: Close the gaps
Check each of these before writing:
```bash
# Several active pricing procedure versions? Same start date → Rank decides; tell the presenter to verify on a line's price waterfall
sf data query --target-org "$ORG" -q "SELECT ApiName, VersionNumber, IsActive, Rank, StartDateTime, EndDateTime FROM ExpressionSetVersion WHERE ExpressionSet.ApiName = 'RLM_DefaultPricingProcedure' ORDER BY VersionNumber"

# Custom product-browse flows: which screen component do they use?
sf project retrieve start -m "Flow:<CustomDiscoverFlow>" --target-metadata-dir {{OUT_DIR}}/browse/custom --unzip --target-org "$ORG"
grep -o "<extensionName>[^<]*" $(find {{OUT_DIR}}/browse/custom -name "*.flow") | sort -u
```
- Trace every custom LWC → Apex → standard action yourself. Verify every claim in code before putting it in the guide; inferred claims have been wrong (see Troubleshooting).
- If configuration is missing for a requested topic (for example, no tier schedule for the customer's products), ask the user how to handle it: show a generic example from another catalog, plan a separate build, or cover it conceptually.

### Step 5: Plan and get approval
Write the plan (planner tool) with:
- the outline: cover, agenda with timing, demo record cheat sheet, before-the-call checklist, one section per topic (talk track / click path / under-the-hood table / custom callout), and one appendix per deep-dive question;
- the demo records (with Ids);
- the gaps and how each is handled.

If the workspace's plan file is shared with other agents, back it up before writing your plan and restore it afterwards. End the turn and wait for **Begin Build**.

### Step 6: Build the spec and generate the document
1. Start from `private/rc-70-admin-demo-call-guide/demo-guide-spec.example.json` if present, otherwise an empty spec with the same keys (`customer`, `title`, `subtitle`, `meta`, `intro`, `footer`, `custom_label`, `topics`), and copy it to `{{WORK_DIR}}/spec.json` and replace its content with your research. Keep the structure:
   - top level: `title`, `subtitle`, `meta`, `intro`, `footer`, `custom_label`, `blocks`.
   - block types: `heading`, `para`, `label`, `bullets`, `steps` (numbered; restarts at 1), `table` (optional `widths` in inches, total ≤ 6.9), `callout` (`style` info / note / custom), `topic` (`num`, `title`, `minutes`, `talk[]`, `click[]`, `tech{headers, rows}`, `custom[]`), `pagebreak`.
   - inline markup: `**bold**`, `` `code` ``. Put API names in backticks.
   - the recommended block order is shown in the example: cover blocks → Agenda table → cheat sheet table → "Before the call" callout → pagebreak → topics → pagebreak → Appendix A–D headings with tables and bullets.
2. Generate:
   ```bash
   cp build_demo_guide.py {{WORK_DIR}}/build_demo_guide.py
   cd {{WORK_DIR}} && python3 build_demo_guide.py spec.json {{CUSTOMER}}_Admin_Demo_Guide.docx
   ```

Content rules:
- Name standard actions by their API names (`initiateAmendment`, `createOrdersFromQuote`, …) and say which flow calls them.
- Separate standard from custom: orange `custom` callouts (or `topic.custom`) hold anything built for the customer.
- Label anything inside managed components as "standard component; inferred".
- Put pre-call verification items (e.g. which procedure version runs) in the "Before the call" callout.

### Step 7: Render and review the layout
```bash
cd {{WORK_DIR}} && soffice --headless --convert-to pdf {{CUSTOMER}}_Admin_Demo_Guide.docx >/dev/null 2>&1
pdftoppm -r 50 -png -f 1 -l 3 {{CUSTOMER}}_Admin_Demo_Guide.pdf pg
python3 -c "import pypdf; print(len(pypdf.PdfReader('{{CUSTOMER}}_Admin_Demo_Guide.pdf').pages))"
```
Look at the PNGs:
- narrow columns that wrap ("1 0", "Mi n") need wider `widths` on that table;
- click-path numbers must restart at 1 in each topic;
- callouts should be shaded.

Fix the spec and regenerate.

### Step 8: Deliver
1. Report the full paths of the generated .docx and .pdf in `{{WORK_DIR}}`; the user opens them locally.
2. Never upload to public file-sharing sites.

## Verify
- Every topic in `{{TOPICS}}` appears in order, with a talk track, numbered click path (restarting at 1), and an under-the-hood table.
- Every deep-dive question has an appendix, linked from its topic section.
- Every API, flow and Apex name in the guide appears in the research output or was checked in code. Inferred items are labelled.
- The PDF renders and the page count is reasonable (12–20 pages for 10 topics).
- The reference (or asset) exists and contains the .docx and the .pdf.

## Undo (draft, untested: run on a scratch org before relying on it)
This skill only reads the org (queries and retrieves into `{{OUT_DIR}}`); it creates nothing in Salesforce, so there is nothing to undo there. Confirm with the user (AskUserQuestion) before deleting any local files, since the guide may be wanted again.
1. Remove the generated guide: `rm {{WORK_DIR}}/{{CUSTOMER}}_Admin_Demo_Guide.docx {{WORK_DIR}}/{{CUSTOMER}}_Admin_Demo_Guide.pdf {{WORK_DIR}}/pg-*.png`.
2. Remove the build and research folders (`{{WORK_DIR}}`, `{{OUT_DIR}}`), including retrieved flexipage and flow copies. Retrieves wrote only to these folders, not to an SFDX project.
3. If Step 5 backed up a shared plan file and the restore did not happen, restore it from the backup.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
