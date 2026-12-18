---
name: rc-60-close-won-create-order
description: "Use when adding a Close Won & Create Order action to the Opportunity page in a Revenue Cloud (RLM) org: one click picks the quote, activates a contract dated to the quote, closes the opportunity, runs RLM_CreateOrdersFromQuote, then a background flow aligns the order to the quote and contract. Covers new business and renewals. Not for amendments (RC-64) or renewal-quote creation (RC-62)."
---

# RLM "Close Won & Create Order" Opportunity Action (contract + order dated to the quote) · RC-60 v4

## Overview
Adds a **Close Won & Create Order** button to the Opportunity record page in a Revenue Cloud (RLM) org, plus a small background flow that lines the order up with the quote and contract. One click does the whole "won the deal → contract → order" step.

**Invariant (new business and renewals): Order start = Contract start = Quote start, and the contract renews every 1 year.** The contract is always activated before the order exists.

1. **Pick the quote:** the opportunity's synced quote, or one chosen from a list. Rejected and Denied quotes are hidden.
2. **Readiness check before any change:** Bill To contact, quote lines, Bill To and Ship To street, city and country (the same rules as `RLM_CreateOrdersFromQuote`). If any fails, the flow stops and nothing changes.
3. **Confirm screen with the real dates**, e.g. "Create and activate a new 36-month contract from the quote, 2027-01-01 to 2029-12-31, renewing every 1 year, with no contracted prices. 4. Create the order from the quote, starting January 1, 2027."
4. **Contract for this quote:**
   - **use** an already-activated one, **reuse** an open one linked to the quote, or **create** one with the standard `createContract` action (`CONTRACT_HEADER_ONLY`);
   - **renewal quotes always get a new contract** (the old contract on `Quote.ContractId` is ignored);
   - then set **StartDate = quote start**, **ContractTerm = quote term** (fallback: latest term-defined line end, then 12), **RenewalTerm2 = 1**, **RenewalTermUnit = Annual**, **SourceQuoteId = quote**, and **activate** it.
5. Set the opportunity to **Closed Won**, the quote to **Accepted**, and **clear `Quote.ContractId`** (ordering fails if the quote is linked to a future-start contract).
6. Run the standard screen flow `RLM_CreateOrdersFromQuote`. The order is created **dated today** (the platform action has no date input).
7. **Seconds later, in the background,** `{{PREFIX}}_Order_Align_To_Quote_Contract`:
   - sets Order EffectiveDate = quote start and Order.ContractId = the contract;
   - sets Quote.ContractId = the contract;
   - syncs the quote to the opportunity (`syncQuoteOpportunity`).

In the RC-00 storyline, scenes S5 (contract) and S6 (close won + order) are **one click**.

**Source of truth:** `QB_Close_Won_Create_Order` **v4** and `QB_Order_Align_To_Quote_Contract` **v2**, active in the source demo org (Dec 15, 2026). The generator's default output is byte-identical to both. They're based on the reference org's `RLM_Close_Won_Create_Order` v2 (`<test-org-alias>`).

## Prerequisites

### Required connections
- A Salesforce org connection with System Administrator access. Target org alias is in `$ORG` (see CLAUDE.md, Conventions).

### Other requirements
- Revenue Cloud / RLM with the screen flow **`RLM_CreateOrdersFromQuote`** active (input `quoteId`, String).
- Standard invocable actions **`createContract`** and **`createOrdersFromQuote`** (listed by the REST standard-actions endpoint), and the flow action type **`syncQuoteOpportunity`**. The sync action is **not** listed by that endpoint (it returns "Invalid Action Type"); it exists only for flows, so the validate-only deploy of the align flow in Step 3 is its check. The RC-00 org check records `createContractActionAvailable` and `createOrdersActionAvailable`.
- `Contract.RenewalTermUnit` has an **`Annual`** value. There is no "Years" value; Annual is the year option.
- `Quote.RLM_TermMonths__c` / `RLM_EndDate__c` are used if present (QuantumBit). Renewal quotes leave them blank, so the term comes from the latest term-defined line end.
- An Opportunity Lightning record page with **Dynamic Actions**, and the app it's assigned to.

### Placeholders
| Placeholder | Meaning | QuantumBit value |
|---|---|---|
| `{{PREFIX}}` | Name prefix for both flows and the action | `QB` |
| `{{CLOSED_WON_STAGE}}` | Won StageName value | `Closed Won` |
| `{{QUOTE_ACCEPTED_STATUS}}` | Quote Status value for accepted | `Accepted` |
| `{{OPP_FLEXIPAGE}}` | Opportunity record page for the button | `RLM_Opportunity_Record_Page` |
| `{{ANCHOR_ACTION}}` | Existing action to place the button after | `Opportunity.QB_Guided_Quote` |

## Files in this recipe
| File | Use |
|---|---|
| `Close_Won_Create_Order.flow-meta.xml` | **v4 template**: the screen flow, prefix-free (the align-flow name is a `__PREFIX__` token in its description) |
| `Order_Align_To_Quote_Contract.flow-meta.xml` | **v2 template**: record-triggered flow on Order (after insert, `QuoteId` set, Status Draft, async after commit). **Required** |
| `gen_close_won_create_order.py` | **Preferred.** Writes both flows. Config: `PREFIX`, `CLOSED_WON`, `ACCEPTED`, `APPROVAL_FIELD` (**None = no approval gate, the default**), `API_VERSION` |
| `Opportunity.Close_Won_Create_Order.quickAction-meta.xml` | Flow quick action template |
| `flexipage-action-snippet.xml` | `valueListItems` entry for the highlights panel |
| `legacy-v3-*`, `legacy-v1-*` | Earlier versions, for reference only |

## Preflight (Step 1, read-only on the org)
If anything conflicts, ask the user (AskUserQuestion) before building.
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT DeveloperName, ActiveVersionId FROM FlowDefinition WHERE DeveloperName IN ('RLM_CreateOrdersFromQuote','{{PREFIX}}_Close_Won_Create_Order','{{PREFIX}}_Order_Align_To_Quote_Contract')"
for a in createContract createOrdersFromQuote; do sf api request rest "/services/data/v$API_VERSION/actions/standard/$a" --target-org "$ORG" | head -c 120; echo; done
sf sobject describe --sobject Contract --target-org "$ORG" --json | jq -r '.result.fields[]|select(.name=="RenewalTermUnit")|[.picklistValues[].value]|join(", ")'   # needs Annual
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT EntityDefinition.QualifiedApiName, ValidationName FROM ValidationRule WHERE Active = true AND EntityDefinition.QualifiedApiName IN ('Opportunity','Quote','Order','Contract')"
sf data query --target-org "$ORG" -q "SELECT ApiName, TriggerType FROM FlowDefinitionView WHERE IsActive = true AND TriggerObjectOrEventLabel IN ('Opportunity','Quote','Order','Contract')"
```
- If either action is missing, stop: Contracts for Revenue Cloud must be enabled. If the Step 3 validate-only deploy rejects `syncQuoteOpportunity`, remove the `Sync_Quote` step from the align flow and sync the quote in the UI instead.
- If a `{{PREFIX}}_Close_Won_Create_Order` flow already exists, back it up first: `sf project retrieve start -m Flow:{{PREFIX}}_Close_Won_Create_Order --target-org "$ORG" --output-dir bak`.
- Other Order after-insert automation should not set `EffectiveDate` or `ContractId`.

## Build

### Step 2: Generate both flows and the action
```bash
P=~/close-won-order; R=${CLAUDE_SKILL_DIR}
mkdir -p $P/force-app/main/default/quickActions && cd $P
printf '{"packageDirectories":[{"path":"force-app","default":true}],"sourceApiVersion":"%s"}' "$API_VERSION" > sfdx-project.json
cp $R/gen_close_won_create_order.py gen.py
# edit the config block: PREFIX, CLOSED_WON, ACCEPTED; leave APPROVAL_FIELD = None unless the user asks for the gate
python3 gen.py $R
python3 - "$R" QB <<'PY'     # quick action; the placeholder is built in code, never typed in the shell
import sys; R, PFX = sys.argv[1], sys.argv[2]; tok = '{' * 2 + 'PREFIX' + '}' * 2
src = open(R + '/Opportunity.Close_Won_Create_Order.quickAction-meta.xml').read().replace(tok, PFX)
open(f'force-app/main/default/quickActions/Opportunity.{PFX}_Close_Won_Create_Order.quickAction-meta.xml', 'w').write(src)
PY
python3 -c "import xml.dom.minidom,glob;[xml.dom.minidom.parse(f) for f in glob.glob('force-app/**/*.xml',recursive=True)];print('xml ok')"
```
**Optional approval gate.** Set `APPROVAL_FIELD = 'RLM_Approval_Status__c'` only if the user wants it. The flow then stops quotes whose approval is Pending or Rejected (or whose status is Rejected, Denied, Needs Review or In Review) before anything changes. The gate is inserted after `Get_Quote`, wherever it points (v4: `Get_Latest_Ending_Line`).

### Flow logic (screen flow `{{PREFIX}}_Close_Won_Create_Order`)
| # | Element | Behaviour |
|---|---|---|
| 1 | Get_Opportunity | Already closed → message, end |
| 2 | Quote selection | SyncedQuoteId, or the radio picker (newest first; Rejected and Denied hidden) |
| 3 | Get_Quote | + `OriginalActionType`, StartDate, EndDate, RLM_EndDate__c, RLM_TermMonths__c |
| 4 | Get_Latest_Ending_Line | QuoteLineItem with SellingModelType = TermDefined and EndDate set, newest EndDate first (renewal term fallback) |
| 5 | Get_Activated_Contract / Get_Any_Contract | Linked by `fx_Quote_Contract_To_Match` (blank for renewals) or SourceQuoteId. "Any" excludes Canceled, Contract Expired, Rejected and Signature Declined |
| 6 | Dec_Order_Readiness | The 4 order rules; lists what's missing; end, nothing changed |
| 7 | Scr_Confirm | 1 Closed Won · 2 Accepted · 3 `fx_Contract_Step` (start → end, renewing every 1 year) · 4 "Create the order from the quote, starting `fx_Contract_Start`" |
| 8 | Dec_Contract_Mode | **None** (activated exists → `Stamp_Source_Quote`) · **Create** (`createContract`) · **Reuse** (`Asg_Reuse_Contract`) |
| 9 | Update_Contract_Terms → Activate_Contract | StartDate = `fx_Contract_Start`; ContractTerm = `fx_Term_Months`; RenewalTerm2 = 1; RenewalTermUnit = Annual; SourceQuoteId; Status = Activated |
| 10 | Update_Opportunity / Update_Quote | StageName = `{{CLOSED_WON_STAGE}}`; Status = `{{QUOTE_ACCEPTED_STATUS}}` **and ContractId cleared** |
| 11 | Create_Order subflow | `RLM_CreateOrdersFromQuote` (`quoteId`) |

Every DML and action step has a fault connector to `Scr_Error`.

**Formulas:**
- `fx_Quote_Contract_To_Match` = `IF(TEXT(Get_Quote.OriginalActionType) = "Renew", "", Get_Quote.ContractId)`
- `fx_Contract_Start` = `BLANKVALUE(Get_Quote.StartDate, $Flow.CurrentDate)`
- `fx_Term_Months`: `RLM_TermMonths__c`, else months(quote start … `BLANKVALUE(RLM_EndDate__c, EndDate)`), else months(quote start … latest line EndDate), else 12. Here months(s, e) = `MAX(1, (YEAR(e+1) − YEAR(s)) * 12 + MONTH(e+1) − MONTH(s))`.
- `fx_Contract_End` = `ADDMONTHS(fx_Contract_Start, fx_Term_Months) − 1`
- Clearing the lookup uses an `inputAssignment` with **no value**; `$GlobalConstant.EmptyString` is rejected on a lookup field.

### Background flow `{{PREFIX}}_Order_Align_To_Quote_Contract`
Record-triggered on **Order, after insert**, entry `QuoteId != null` and `Status = Draft`, on the **async after-commit** path:
1. `Get_Quote` (StartDate) → `Get_Contract` (SourceQuoteId = Order.QuoteId, Status = Activated, newest ActivatedDate) → `Dec_Has_Contract`.
2. `Align_Order`: EffectiveDate = quote start and ContractId = the contract, in one update.
3. `Link_Quote`: Quote.ContractId = the contract.
4. `Sync_Quote`: flow action `syncQuoteOpportunity` with `quoteId`. This is the same platform sync as the **Initiate Sync** on the quote (standard Quote action `QuoteToOpportunitySync`, already on `RLM_Quote_Record_Page`) button, run automatically. If `isSuccess` is false, `Note_Sync_Error` writes Order.Description.

The **Initiate Sync** button does **not** trigger this flow; the flow fires only when an order is created. Clicking it is the manual way to do step 4.

If the quote has no contract of its own (for example an amendment), nothing happens. Faults write a short note to Order.Description.

### Step 3: Validate, then deploy
```bash
sf project deploy start --source-dir force-app --target-org "$ORG" --dry-run --wait 20
sf project deploy start --source-dir force-app --target-org "$ORG" --wait 20
sf data query --use-tooling-api --target-org "$ORG" -q "SELECT Definition.DeveloperName, VersionNumber, Status FROM Flow WHERE Definition.DeveloperName IN ('{{PREFIX}}_Close_Won_Create_Order','{{PREFIX}}_Order_Align_To_Quote_Contract') AND Status = 'Active'"
```
Both must be Active, and the align flow must deploy **with** the Close Won flow.

### Step 4: Add the button to the Opportunity record page
Retrieve the page fresh, right before editing; skip this step if the button is already there.
```bash
rm -rf opppage && sf project retrieve start -m "FlexiPage:{{OPP_FLEXIPAGE}}" --target-org "$ORG" --target-metadata-dir opppage --unzip
grep -n "<value>Opportunity\." opppage/unpackaged/flexipages/{{OPP_FLEXIPAGE}}.flexipage
```
Insert `flexipage-action-snippet.xml` (prefix replaced by a script) after the `</valueListItems>` that closes `{{ANCHOR_ACTION}}`, then deploy at **API $API_VERSION**.

## Verify
Use **one ZZ-TEST account per test run** (USD, QB-API × 1, Term Annual), and list it in cleanup. Ask the user first (AskUserQuestion): activated contracts and orders **can't be deleted**.

| Case | Setup | Expected |
|---|---|---|
| **N1: future start** | Quote 2027-01-01, 36 months | Contract **2027-01-01 → 2029-12-31**, 1 / Annual, Activated; order EffectiveDate **2027-01-01** (after a few seconds); quote Accepted + linked; opp Closed Won |
| **N2: starts today** | Quote start = today (org time zone), 12 months | Contract and order start today; on activation the asset lifecycle = contract dates; a renewal opportunity is created |
| **N3: reuse** | Draft contract linked by SourceQuoteId | Same contract re-dated to the quote (e.g. 2027-02-01 → 2029-01-31, 24 months) and activated; order dated 2027-02-01 |
| **N4: not ready** | No Bill To contact | "isn't ready for ordering … Nothing was changed" |
| **Renewal** | Renewal quote (starts the day after the old contract end; term fields blank) | **New** contract from the renewal start, term from the latest line end, 1 / Annual; old contract untouched; order dated to the renewal start; on activation the asset is extended |
| **Sync** | Any case above | `Opportunity.SyncedQuoteId` = quote, opportunity products = quote lines, Amount = quote total; Order.Description empty |

```bash
sf data query --target-org "$ORG" -q "SELECT ContractNumber, Status, StartDate, EndDate, ContractTerm, RenewalTerm2, RenewalTermUnit FROM Contract WHERE SourceQuoteId = '<quoteId>'"
sf data query --target-org "$ORG" -q "SELECT OrderNumber, Status, EffectiveDate, ContractId, Description FROM Order WHERE QuoteId = '<quoteId>'"
sf data query --target-org "$ORG" -q "SELECT StartDate, ContractId, Status, Opportunity.SyncedQuoteId, Opportunity.Amount, GrandTotal FROM Quote WHERE Id = '<quoteId>'"
```
The source demo org evidence (Dec 15, 2026): N1 contract 00000111 / order 00000112; N2 00000112 / 00000113; N3 00000110 / 00000114; renewal 00000113 / 00000115. The sync step is deployed but **not yet verified**.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Activated contracts and orders created during tests can't be deleted; leave them and the ZZ-TEST accounts.
1. **Remove the button:** retrieve `{{OPP_FLEXIPAGE}}`, delete the `valueListItems` entry added in Step 4, deploy at `$API_VERSION`.
2. **Deactivate both flows** (Setup → Flows, or redeploy with `<status>Obsolete</status>`). Active flows can't be deleted.
3. **Delete** `{{PREFIX}}_Close_Won_Create_Order`, `{{PREFIX}}_Order_Align_To_Quote_Contract` and the generated quick action: `sf project delete source -m "Flow:..." -m "QuickAction:..." -o "$ORG"` (take the quick action name from the generated file name).
4. If Step 1 backed up an earlier version of either flow, redeploy the backup.
5. Verify no `{{PREFIX}}_Close_Won_Create_Order` row remains in `FlowDefinitionView` and the Opportunity page no longer shows the button.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
