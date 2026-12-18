---
name: rc-22-partner-pricing
description: "Use when setting up partner pricing in a Revenue Cloud (RLM) org: a Partner_Price_Adjustment_Matrix decision matrix keyed by the quote's Partner Account, loaded rows, and a V2 of RLM_DefaultPricingProcedure that writes PartnerDiscountPercent and PartnerUnitPrice on quote lines, with test and undo. Not for general pricing-procedure edits or the DISTI channel discount procedure."
---

> **#Standard** · Part of the RC-00 Standard set. Owned by **A2**, Wave 1, after RC-01. **v2 (Dec 2026): partner pricing in quotes is the default path** (`partnerPricing.wirePricing = true`). Set it to `false` to stop after Step 3 (table only).

# RC-22 Catalog · Partner Pricing End to End (Revenue Cloud): table → quote pricing → test → undo

## Overview
A partner lookup table keyed by the quote's **Partner Account** returns a discount %. A new version (**V2**) of the default pricing procedure reads it and writes **`PartnerDiscountPercent`** and **`PartnerUnitPrice`** on every quote line. The customer's `NetUnitPrice` is unchanged.

| Piece | Name / value |
|---|---|
| Lookup table | `Partner_Price_Adjustment_Matrix` (Decision Matrix, BRE), version `Partner_Price_Adjustment_Matrix_V1` |
| Columns | input `PartnerAccount` (Text, 18-char Account Id) → outputs `AdjustmentType` (Text, `Percent`), `AdjustmentValue` (Number) |
| Rows | One per account with **Enable as Partner** (`IsPartner = true`). QuantumBit: Cloud Distributors 30 · Robot Resellers 20 · default 20 |
| Pricing recipe | `NGPDefaultRecipe`, with a **ListPrice** `PricingRecipeTableMapping` pointing at the table |
| Pricing procedure | `RLM_DefaultPricingProcedure`: V1 (shipped) → **V2** "(Partner Pricing)", **activated by deploy** |
| V2 steps | `PartnerDiscount` (List Price, after "Get base prices from price book") · group `PartnerPricing` (before proration) with `LinesWithPartnerDiscount` (filter) and `PartnerUnitPriceCalc` (formula) · constant `Constant_UnitPrice_Partner_Price_Adjustment_Matrix_LP` |

**Proven:**
- **The source demo org (Dec 15, 2026):** V2 active, matrix V1 enabled, Cloud Distributors 30% / Robot Resellers 20%. A place-API test quote on QuantumBit Subscription $360 gave PartnerDiscountPercent **30** and PartnerUnitPrice **252**, with NetUnitPrice unchanged. `reference-source-org-RLM_DefaultPricingProcedure-V1V2.xml` is that org's working file.
- **Admin demo org (Dec 14):** full build, test and undo. 35% gave 3,000 → 1,950 and 360 → 234.
- `build_partner_v2.py` run on that org's V1 reproduces its V2 exactly (steps, parameters, sequence numbers, constant).

## Prerequisites
- A Salesforce org connection (System Administrator), Revenue Cloud with Salesforce Pricing and BRE lookup tables. Target org alias is in `$ORG` (see CLAUDE.md, Conventions).
- Partner accounts with **Enable as Partner** on. The quote's Partner Account lookup only offers partner accounts.
- Use `$API_VERSION` (68.0) for `sourceApiVersion` and `--api-version` on the procedure. At 66.0 the retrieved file fails with `Property 'dataType' not valid`.

### Files
| File | Purpose |
|---|---|
| `Partner_Price_Adjustment_Matrix.decisionMatrixDefinition-meta.xml` | Table + V1 (Draft, startDate 2026-01-01) |
| `load-partner-rows.apex` | Row loader: idempotent, dry run by default, per-partner %, default %, copy-from-version, `BLOCKED` report |
| `build_partner_v2.py` | Adds the V2 partner steps to a retrieved procedure file |
| `reference-source-org-RLM_DefaultPricingProcedure-V1V2.xml` | Working V1 + V2 from the source demo org, for comparison |
| `partner-matrix.example.json`, `context-partner-attribute.xml` | Row shape; context attribute (only if the context lacks `PartnerAccount__c`) |
| `pricing-procedure-partner-steps.xml` | **Superseded** (old `ListContainer` name); use the builder |

## Preflight (Step 0, read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
mkdir -p pp/force-app && cd pp && printf '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"%s"}' "$API_VERSION" > sfdx-project.json
sf project retrieve start -o "$ORG" -m "ContextDefinition:RLM_SalesTransactionContext" -m "ExpressionSetDefinition:RLM_DefaultPricingProcedure" --api-version "$API_VERSION"
grep -c "PartnerAccount__c" force-app/main/default/contextDefinitions/RLM_SalesTransactionContext.contextDefinition-meta.xml                       # > 0
grep -c "PartnerDiscountPercent\|PartnerUnitPrice" force-app/main/default/contextDefinitions/RLM_SalesTransactionContext.contextDefinition-meta.xml   # > 0
sf data query -o "$ORG" -q "SELECT Id, DeveloperName, IsActive FROM PricingRecipe WHERE DeveloperName='NGPDefaultRecipe'"
sf data query -o "$ORG" -q "SELECT ApiName, IsActive FROM ExpressionSetVersion WHERE ApiName LIKE 'RLM_DefaultPricingProcedure%'"
sf data query -o "$ORG" --use-tooling-api -q "SELECT DeveloperName, VersionNumber, Status FROM ExpressionSetDefinitionVersion WHERE DeveloperName LIKE 'RLM_DefaultPricingProcedure%'"
sf data query -o "$ORG" -q "SELECT Id, Name, VersionNumber, IsEnabled FROM CalculationProcedureVersion WHERE CalculationProcedure.Name LIKE '%Default Pricing Procedure%'"
sf data query -o "$ORG" -q "SELECT ExpressionSetApiName, CriteriaLogic FROM ProcedurePlanOption"
sf data query -o "$ORG" -q "SELECT ProcedurePlanOption.ExpressionSetApiName, FieldPath, Operator FROM ProcedurePlanCriterion"
sf data query -o "$ORG" -q "SELECT Id, Name, IsPartner, Type, BillingCity FROM Account WHERE IsPartner = true ORDER BY Name"
```
Read the results:
- **Context:** QuantumBit orgs already have `PartnerAccount__c` (mapped to `Quote.PartnerAccountId`) and the two line attributes, so skip any context change. Otherwise add the attribute in a new context version (`context-partner-attribute.xml`).
- **Version status: all three sources must agree.** These are the retrieved `<status>`, Tooling `ExpressionSetDefinitionVersion.Status` and runtime `ExpressionSetVersion.IsActive`. A retrieve can show `Inactive` for the version that is actually running (the source demo org showed this).
- **Leftover runtime versions:** every `CalculationProcedureVersion` must match an `ExpressionSetVersion`. An extra one (e.g. an enabled "version 2 … (QBD Partner Pricing)" with no design-time version) blocks the new V2 with `duplicate value found: CalculationProcedureId`. Back it up to JSON, then **after confirming with the user (AskUserQuestion)** disable and delete it in anonymous Apex (DML on `CalculationProcedureVersion` is allowed).
- **Routing:** in QuantumBit orgs `RLM_Quote_Pricing_Procedure_Plan` sends quotes whose `PartnerAccount.BillingAddress IsNotNull` to `RLM_PRM_DISTI_Pricing_Procedure`, which applies its own channel discount and doesn't run these steps. In the source demo org the place-API path still applied V2 for Cloud Distributors (which has a billing address), and the DISTI channel table was empty. **Test both paths** (Steps 9 and 10). If a path routes to DISTI, demo with a partner that has **no billing address** (optional Step 1b) or add the same steps to the DISTI procedure. Don't change the procedure plan.
- If only V1 exists and V1 is truly active, back it up: `mkdir -p ../original && cp force-app/main/default/expressionSetDefinition/RLM_DefaultPricingProcedure.expressionSetDefinition-meta.xml ../original/`.
- **Confirm which pricing procedure the org actually runs** before planning the change. It may not be `RLM_DefaultPricingProcedure`. Check the procedure named in Revenue Settings, then list its versions and which one is active:
  ```bash
  sf data query -o "$ORG" -q "SELECT ExpressionSetDefinition.DeveloperName, VersionNumber, IsActive, Rank FROM ExpressionSetVersion WHERE ExpressionSetDefinition.DeveloperName = '<PROCEDURE>' ORDER BY VersionNumber"
  ```
  Then apply D-06 (rank = version).

## Build

### Step 1: Partners first
**Every partner row must exist before any pricing procedure version references the table, even an inactive one.** Enable *Enable as Partner* on each intended partner. QuantumBit has Cloud Distributors and Robot Resellers. Robot Resellers has Type = Reseller but is enabled as a partner; the loader keys on `IsPartner`, not Type.

**Step 1b (optional): demo partner with no billing address.** Use this only if the UI path routes partner quotes to DISTI. Create the account, set `IsPartner = true`, leave the billing address blank, and add it to `percentByPartnerName` (e.g. 35).

### Step 2: Deploy the table (Draft)
```bash
mkdir -p mdapi/decisionMatrixDefinition
cp ${CLAUDE_SKILL_DIR}/Partner_Price_Adjustment_Matrix.decisionMatrixDefinition-meta.xml mdapi/decisionMatrixDefinition/Partner_Price_Adjustment_Matrix.decisionMatrixDefinition
printf '%s\n' '<?xml version="1.0" encoding="UTF-8"?>' '<Package xmlns="http://soap.sforce.com/2006/04/metadata"><types><members>Partner_Price_Adjustment_Matrix</members><name>DecisionMatrixDefinition</name></types><version>66.0</version></Package>' > mdapi/package.xml
sf project deploy start --metadata-dir mdapi -o "$ORG" --wait 20
```
Keep `<startDate>` (required) and `<status>Draft</status>`; rows can only be added while the version is disabled.

### Step 3: Load the rows and enable the table
Copy `${CLAUDE_SKILL_DIR}/load-partner-rows.apex` to the working folder and edit its constants there. It ships with `DRY_RUN = true` and the QuantumBit percentages. Run it, read the report, set `DRY_RUN = false`, and run it again:
```bash
sf apex run -o "$ORG" -f load-partner-rows.apex --json | python3 -c "import json,sys;l=(json.load(sys.stdin).get('result',{}).get('logs') or '');i=l.find('|DEBUG|TXDONE');print(l[i+7:i+500])"
sf data query -o "$ORG" -q "SELECT IsEnabled FROM CalculationMatrixVersion WHERE ApiName='Partner_Price_Adjustment_Matrix_V1'"
sf data query -o "$ORG" -q "SELECT InputData, OutputData FROM CalculationMatrixRow WHERE CalculationMatrixVersion.ApiName='Partner_Price_Adjustment_Matrix_V1'"
```
Expect `TXDONE partners=N newRows=N`, one `add` per partner and then `version enabled`. Rows use the **18-character** Account Id. Keep `INCLUDE_TYPE_PARTNER = false`: with `true`, Type = Partner test or customer records get picked up (Foster Partners, Northbridge Health Partners and Probe Partner ZZ in the source demo org).

**`partnerPricing.wirePricing = false` stops here** (table only).

### Step 4: Register the table in the pricing recipe
```bash
sf data query -o "$ORG" -q "SELECT Id FROM PricingRecipe WHERE DeveloperName='NGPDefaultRecipe'"                              # 12G…
sf data query -o "$ORG" -q "SELECT Id FROM DecisionMatrixDefinition WHERE DeveloperName='Partner_Price_Adjustment_Matrix'"   # 9QN…
sf data create record --sobject PricingRecipeTableMapping --values "PricingRecipeId=<12G Id> PricingComponentType=ListPrice LookupTableId=<9QN Id>" --target-org "$ORG"
```
Apex DML isn't allowed on `PricingRecipeTableMapping`; use the record API with the long flags.

### Step 5: Get the table's lookup Id
```bash
sf data query -o "$ORG" -q "SELECT Id FROM CalculationMatrix WHERE UniqueName='Partner_Price_Adjustment_Matrix'"   # 0lI… = LookUpId
```

### Step 6: Build V2
```bash
mkdir -p build/force-app/main/default/expressionSetDefinition && cd build
printf '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"%s"}' "$API_VERSION" > sfdx-project.json
cp ../original/RLM_DefaultPricingProcedure.expressionSetDefinition-meta.xml force-app/main/default/expressionSetDefinition/
cp ${CLAUDE_SKILL_DIR}/build_partner_v2.py build_partner_v2.py
python3 -I build_partner_v2.py force-app/main/default/expressionSetDefinition/RLM_DefaultPricingProcedure.expressionSetDefinition-meta.xml <0lI Id> Inactive Active
# -> "V2 written: partner discount at seq 4, partner pricing group at seq 24; V1=Inactive V2=Active"
```
Options: `--prefix` (only if V1 already has steps with these names), `--matrix` / `--matrix-label` for another table, and `--v2-label`.

### Step 7: Activate V2 by deploy (never by record update)
> **Rule: rank = version.** Every pricing procedure version's rank matches its version number (V1 rank 1, V2 rank 2, V3 rank 3…). The builder sets V2 to rank 2. A V2 left on rank 1 (copied from V1) clashes with V1 and breaks pricing, which happened in the source demo org on Dec 15. Check the ranks before and after activating:
> ```bash
> sf data query -o "$ORG" -q "SELECT ApiName, VersionNumber, Rank, IsActive FROM ExpressionSetVersion WHERE ApiName LIKE 'RLM_DefaultPricingProcedure%'"   # Rank = VersionNumber on every row
> ```
> RC-02 default D-06 checks and fixes this for every pricing procedure in the org.

```bash
sf project deploy start -o "$ORG" -d force-app/main/default/expressionSetDefinition --api-version "$API_VERSION" --wait 30
sf data query -o "$ORG" -q "SELECT ApiName, IsActive FROM ExpressionSetVersion WHERE ApiName LIKE 'RLM_DefaultPricingProcedure%'"   # V1 false, V2 true
sf data query -o "$ORG" -q "SELECT Name, VersionNumber, IsEnabled FROM CalculationProcedureVersion WHERE CalculationProcedure.Name LIKE '%Default Pricing Procedure%'"   # v2 enabled, v1 disabled
```
- **Never activate V2 by updating `ExpressionSetVersion.IsActive`.** It shows `true` but isn't used at runtime, so the partner fields stay empty.
- **If the deploy fails** with `LatestVersionSnapshotId not found`, or with "can't update … because it's active" (V1 still active), use the sequence that worked in the source demo org on Dec 15:
  1. Re-run the builder with `Active Draft` and deploy. This creates V2 as Draft with its snapshot.
  2. **Keep** the Draft V2; don't delete it.
  3. Deactivate V1 by record update (`ExpressionSetVersion.IsActive = false`). An `UNKNOWN_EXCEPTION` may come back; poll until V1 reads false.
  4. **Immediately** re-run the builder with `Inactive Active` and deploy.

  Between steps 3 and 4 the org has **no active default procedure** (under 30 s in testing). If step 4 fails, deploy the V1 backup as Active straight away; that restored V1 in about 20 s.
- Stop redeploying once V2 is active. Content changes always go into a new version.
- **"Assign a unique rank …" is not harmless.** It means two versions share a rank. Set `Rank = VersionNumber` on the newer version by record update (`ExpressionSetVersion.Rank`), or in Setup → Pricing Procedures → the version → Rank, then re-run the rank check.
- With distinct ranks (V1 rank 1, V2 rank 2), the source demo org ran correctly with **both** versions active (Dec 15); the higher rank is the one that applies.

### Step 8: Sync pricing data
```bash
sf api request rest "/services/data/v$API_VERSION/connect/core-pricing/sync/syncData" -o "$ORG"    # {"success": true}
```
Wait **60–70 seconds** before testing.

## Verify

### Step 9: Place-API test quote
Find a USD **Term Annual** price book entry (QuantumBit Subscription $360, or Entangle Analytics $3,000) and the partner's Account Id. Save the body as `pp.json`:
```json
{"pricingPref":"System","graph":{"graphId":"p","records":[
 {"referenceId":"refQuote","record":{"attributes":{"type":"Quote","method":"POST"},
   "Name":"ZZ-TEST Partner Pricing","Pricebook2Id":"<Standard Price Book Id>","PartnerAccountId":"<partner Account Id>","CurrencyIsoCode":"USD"}},
 {"referenceId":"refL0","record":{"attributes":{"type":"QuoteLineItem","method":"POST"},
   "QuoteId":"@{refQuote.id}","Product2Id":"<Product2 Id>","PricebookEntryId":"<PBE Id>","Quantity":1,"UnitPrice":360,
   "PeriodBoundary":"Anniversary","StartDate":"2027-01-01","EndDate":"2027-12-31","BillingFrequency":"Annual"}}]}}
```
```bash
sf data query -o "$ORG" -q "SELECT Id, UnitPrice, Product2Id FROM PricebookEntry WHERE Pricebook2.IsStandard=true AND ProductSellingModel.Name='Term Annual' AND CurrencyIsoCode='USD' AND Product2.Name='QuantumBit Subscription'"
sf api request rest "/services/data/v$API_VERSION/connect/rev/sales-transaction/actions/place" -o "$ORG" --method POST --body @pp.json
sf data query -o "$ORG" -q "SELECT Product2.Name, ListPrice, NetUnitPrice, PartnerDiscountPercent, PartnerUnitPrice FROM QuoteLineItem WHERE QuoteId='<Quote Id>'"
```
**Expected (Cloud Distributors 30%):** `PartnerDiscountPercent = 30`, `PartnerUnitPrice = 252` from 360, `NetUnitPrice = 360`. Delete the test quote afterwards.

### Step 10: UI reprice check
Open an existing partner quote (QuantumBit: Harbor View Hotels 00000078, partner Cloud Distributors) and reprice it from the quote page. Expect the same 30% fields and a "Partner Discount" row in the price waterfall. If **10%** shows instead, the UI path routed to `RLM_PRM_DISTI_Pricing_Procedure`: use the Step 1b partner for demos.

## Adding partners later
Once V2 references the table, its only enabled version **can't be disabled**, so V1 rows can't change. The loader reports `BLOCKED` and changes nothing. Instead:
1. Add `Partner_Price_Adjustment_Matrix_V2` to the definition file (`<versionNumber>2</versionNumber>`, `<rank>2</rank>`, a later `<startDate>`, `<status>Draft</status>`, the same columns) and deploy it as in Step 2.
2. Run the loader with `VERSION_API_NAME = 'Partner_Price_Adjustment_Matrix_V2'` and `COPY_FROM_VERSION_API_NAME = 'Partner_Price_Adjustment_Matrix_V1'`.
3. Confirm pricing picks V2 (higher rank, later start) with a test quote before disabling V1.

## Undo (tested 14 Dec; run in this order)
Confirm with the user (AskUserQuestion) before starting: this deletes records and runs a destructive deploy.

1. Delete the partner test quotes (`Database.delete(ids, false)`).
2. **Deactivate V2** by record update (`UNKNOWN_EXCEPTION` is expected; poll until false). `1 rank is already in use` when re-activating V1 means V1 and V2 share a rank; fix the ranks first (V1 = 1, V2 = 2).
3. **Re-activate V1 by deploying the backup** (API `$API_VERSION`). Confirm V1 true and V2 false. Never leave the org without an active default procedure; if V1 doesn't come back, activate it in Setup → Pricing Procedures first.
4. Delete the inactive V2 (`ExpressionSetVersion`). Then **check `CalculationProcedureVersion`**: its v2 must be gone too, or the next build fails with the duplicate error.
5. Delete the `PricingRecipeTableMapping` row with the record API (`sf data delete record --sobject PricingRecipeTableMapping --record-id <12I Id>`).
6. Disable the table version and delete its rows (anonymous Apex).
7. Destructive deploy: `destructiveChangesPre.xml` with `DecisionMatrixDefinitionVersion` `Partner_Price_Adjustment_Matrix_V1`, `destructiveChangesPost.xml` with `DecisionMatrixDefinition` `Partner_Price_Adjustment_Matrix`, and an empty `package.xml`. Don't add `destructiveChanges.xml` as well.
8. Remove any Step 1b demo partner (`IsPartner = false`, then delete).
9. Pricing sync, and verify: only V1 is active, the table is gone, the mapping count is back to the baseline.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
