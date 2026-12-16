---
name: rc-01-demo-seed-data
description: "Use when a fresh Revenue Cloud demo org needs realistic accounts, contacts and opportunities loaded (98/138/239, dates relative to load day). Not for catalog, pricing or quote data."
---

# Demo Org Test Data: Accounts, Contacts & Opportunities

## Overview
Loads a realistic, ready-made set of B2B test data into a fresh Salesforce demo org: **98 accounts, 138 contacts and 239 opportunities**. The set was extracted from the Visual Edge IT pre-release demo org on 2026-11-24. Use it right after spinning up a demo org, so pipelines, account pages, reports and quoting demos have believable data.

- **Data file:** `seed-data.json` holds the full set. `accounts-summary.csv` is a human-readable index (one row per account).
- **Dates:** every date is stored relative to the load day (`{"daysFromLoad": N}`). Close dates, QBR dates and lease expirations always look current, whenever the data is loaded.
- **Standard fields** (`fields`) always load. **Demo-specific custom fields** (`customFields`, e.g. print spend, lease expiration, branch, region, buying role) load only if those fields exist in the target org. Otherwise they are skipped.
- **Complete accounts:** every account has a Phone, Type, Industry, Employees, Annual Revenue, Website, Description, and full Billing and Shipping address (street, city, state, postal code, country). Generated phone numbers use the fictional 555-01xx range; generated firmographics are plausible but fictional (see Step 6). **Every account has at least one contact**; accounts that had none in the source got a generated primary contact (IT or security leader, partner manager for partners).
- **Demo Scenario field:** the standard Account Site field is relabelled **Demo Scenario** and left empty on every account, so it can tag the records a demo storyline uses.
- **Duplicates:** accounts that already exist (same name) or that the org's duplicate rules flag as a match are skipped, with their contacts and opportunities.
- **Links:** contacts and opportunities are created under their account. The account hierarchy (2 parent links) and contact "reports to" links (2) are re-linked after loading.
- **Not included:** record owners (everything is owned by the loading user), record types, price books, products, quotes, contracts, partner links and the two opportunities that had no account.

What's in it:

| | |
|---|---|
| Account types | Customer 60 · Prospect 32 · Partner 4 · Distributor 1 · Other 1 (no blanks) |
| Industries | 22 on every account (Technology, Healthcare, Education, Transportation, Financial Services, Hospitality, Engineering, Government, Manufacturing, Media, …) |
| Opportunity stages | Closed Won 86 · Proposal/Price Quote 54 · Closed Lost 42 · Prospecting 30 · Needs Analysis 8 · Negotiation/Review 8 · Value Proposition 7 · Qualification 2 · other 2 |
| Opportunity types | Existing Customer - Upsell 95 · New Business 55 · Add-On Business 10 · Existing Business 3 · blank 76 |
| Currencies | USD 93 · AUD, CHF, EUR, GBP, JPY 1 each (non-USD only kept when multi-currency is enabled) |

## Prerequisites

### Required Connections
- Salesforce org (target org `$ORG`) with System Administrator access. This is the new demo org; alias below is `$ORG`.

### Other Requirements
- `python3` and the Salesforce CLI on the agent machine (both standard in the workspace).
- The recipe files `seed-data.json` (required), `load_seed.py` and `complete_accounts.py` (the two scripts), and `accounts-summary.csv` (optional), from the recipe reference folder, e.g. `.claude/skills/rc-01-demo-seed-data/`.
- Optional, for the custom fields to load: the demo's custom fields deployed in the target org first (see Notes). Without them, the standard data still loads completely.

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 1: Confirm the target org and check for existing data
Ask the user which connected org to load into if more than one is attached. Never load into a production org without explicit confirmation.
```bash
sf org display --target-org "$ORG" --json | jq '.result | {username, instanceUrl, id}'
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Account"
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Opportunity"
```
If the org already has accounts with the same names, the loader skips those accounts and their children (use `--force` to load them anyway as duplicates).

### Step 2: Prepare a working folder
Run the scripts straight from this skill folder, with a scratch folder for the seed copy and results (`load-result.json` is written next to the seed file):
```bash
mkdir -p .demo/seed && cp "${CLAUDE_SKILL_DIR}/seed-data.json" .demo/seed/
```
`load_seed.py` (`${CLAUDE_SKILL_DIR}/load_seed.py`) loads accounts, contacts and opportunities. API version comes from `$API_VERSION`.

What it does:
- **Schema check:** reads the target org's schema, and drops fields that don't exist and picklist values that aren't allowed, logging each one.
- **Dates:** converts relative dates to real ones.
- **State/country picklists:** if enabled, maps 2-letter values to the State/Country Code fields.
- **Loading:** creates each account with its contacts and opportunities in batches of up to 200 records. A failed batch rolls back as a whole.
- **Duplicate rules:** if a batch is rejected with DUPLICATES_DETECTED, the flagged accounts (and their children) are dropped and the batch is retried automatically. They're listed as `skipped as duplicates`.
- **Response handling:** reads both response shapes the CLI can return (a `{statusCode, headers, body}` wrapper, or the plain body). Older copies of this loader misread the wrapper and reported batches as failed even though they had been written.
- **Re-linking:** restores the parent account and reports-to links.
- **Result file:** writes `load-result.json` with every created Id.

`${CLAUDE_SKILL_DIR}/complete_accounts.py` fills blanks on accounts already in the org (Step 6) and can clear the Demo Scenario field. Its header documents the usage and rules.

### Step 3: Dry run (no writes)
```bash
python3 -I "${CLAUDE_SKILL_DIR}/load_seed.py" "$ORG" .demo/seed/seed-data.json --dry-run
```
Read the output:
- `batches` should be 3 (200 / 200 / 59 records) on an empty org.
- `droppedFields` lists custom fields missing in this org, which is expected without the demo's custom fields.
- `droppedValues` lists picklist values the org doesn't allow (e.g. custom stages like "Negotiate" become "Prospecting"; non-USD currencies are dropped when multi-currency is off).
- `skippedExisting` counts accounts already in the org.

Show the user the dropped fields and values. If they want custom fields or stages kept, add them to the org first, then re-run the dry run. To load standard data only, add `--no-custom`.

### Step 4: Load
```bash
python3 -I "${CLAUDE_SKILL_DIR}/load_seed.py" "$ORG" .demo/seed/seed-data.json
```
Expect `created {'Account': 98, 'Contact': 138, 'Opportunity': 239}` on an empty org, or fewer when accounts already exist. Accounts the duplicate rules match (e.g. "Global Media - GR" against an existing "Global Media") are listed under `skipped as duplicates`. If a batch fails for another reason, the message shows the first error; fix the cause (see Troubleshooting) and re-run. Accounts that loaded are skipped automatically, so re-running is safe.

### Step 5: Relabel Account Site to "Demo Scenario"
The standard Account Site field is renamed to **Demo Scenario**. Standard field labels can't be renamed by a metadata deploy (a CustomObjectTranslation deploy fails with "Cannot translate standard field: Account.Site"), so use Setup:
1. Setup -> **Rename Tabs and Labels** (`/lightning/setup/RenameTab/home`), language **English**.
2. Click **Edit** next to **Accounts**, then **Next** (step 2 of 2, field labels).
3. In the **Account Site** row set Singular = `Demo Scenario`, Plural = `Demo Scenarios`, and untick **Starts with vowel sound**.
4. **Save**.

The classic page can also be opened directly: `/_ui/common/i18n/RenameTabStageManager?id=Account&l=en_US&setupid=RenameTab`.

Leave the separate "Parent Account Site" label as is unless the demo needs it.

### Step 6: Complete accounts already in the org
This updates existing account records (blanks only, plus the website fix): confirm with the user via AskUserQuestion after reviewing the dry run, before the real run.
The seed file ships complete. Accounts that existed before the load (and were skipped), or that were created by hand or by other demo builds, may still lack a phone, type, address, industry or firmographics, or have no contact. Backfill them:
```bash
python3 -I "${CLAUDE_SKILL_DIR}/complete_accounts.py" org "$ORG" --dry-run   # writes complete-accounts-dry-run.json and before.json, changes nothing
python3 -I "${CLAUDE_SKILL_DIR}/complete_accounts.py" org "$ORG"             # add --clear-site to also empty Demo Scenario (Site)
```
Rules (fills blanks only, never overwrites, except the website fix below):
- **Phone:** fictional number in the city's area code, `(AAA) 555-01NN`; international cities use the local format.
- **Type:** Customer if the account has a Closed Won opportunity, Partner if the name contains Partner or Reseller, otherwise Prospect.
- **Billing:** missing parts come from shipping, then from the built-in city table (state, postal code, country). Accounts with no city get a US city.
- **Shipping:** missing parts are copied from billing.
- **Industry** (set first, because revenue and description use it): keyword match on the account name, using standard Industry picklist values, e.g. Bank/Mortgage → Banking, Health/Medical/Clinic → Healthcare & Life Sciences, University/College/School → Education, Construction → Construction, Services/Consulting → Consulting, Tech/Systems/Digital/Cloud/Partner → Technology. Default: Technology. Edit `INDUSTRY_RULES` to change the mapping.
- **Employees:** if Annual Revenue exists, revenue ÷ the industry's revenue per employee; otherwise a band by Type (Customer 250–5,000, Prospect 50–2,500, Partner/Distributor 20–500; test accounts such as "Probe Partner ZZ" 50–500), rounded to a nice number.
- **Annual Revenue:** employees × industry revenue per employee (`RPE`, e.g. Technology $300K, Banking $400K, Healthcare $180K, Education $120K) × 0.8–1.25, rounded to $100K, minimum $1M. Real brands keep their existing figures; generated revenue is an estimate, not a real number.
- **Website:** `https://www.<name slug><country TLD>` (`.co.uk`, `.de`, `.com.au`, `.ca`, `.ch`, `.co.jp`, otherwise `.com`). **Website fix:** a website whose domain is another account's own name slug (a copy error, e.g. Apex Dynamics showing `infinitech.com`) is replaced with the account's own. This is the only overwrite; the dry run prints each one as `website fix:`.
- **Description:** two sentences: size, industry, location and headcount, plus an industry-specific security angle, e.g. "Northwind Bank is a mid-sized bank based in Dallas, TX, with about 310 employees. Protects customer accounts and core banking systems, with strict PCI DSS and audit requirements on privileged access."
- **Contact:** an account with no contacts gets one primary contact: first and last name from fixed lists (picked by the account name), title by industry (e.g. Chief Information Security Officer for Technology, Head of Information Security for Banking, Director of IT for Healthcare; Partner Alliance Manager for partners and resellers), email `first.last@<website domain>`, the account's phone, and the billing address as mailing address. Accounts that already have a contact are left alone. Created Ids are written to `created-contacts.json`.
- **Demo Scenario (Site):** in org mode cleared only with `--clear-site`, so tags added by a demo build are never wiped by accident. Seed mode always clears it (the seed must ship clean).

The values are deterministic, so the same account name always gets the same values, in the seed file and in any org. Running it twice changes nothing the second time (`0 need updates, 0 need a contact`). `before.json` holds every account's prior values; to roll back, PATCH those values back. Check the dry-run file for records owned by another demo build before applying. To re-complete a refreshed seed file: `python3 complete_accounts.py seed seed-data.json`.

## Verify
```bash
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Account"
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Contact"
sf data query --target-org "$ORG" -q "SELECT StageName, COUNT(Id) n FROM Opportunity GROUP BY StageName"
sf data query --target-org "$ORG" -q "SELECT Name, (SELECT Name FROM Contacts), (SELECT Name, StageName, CloseDate FROM Opportunities) FROM Account WHERE Name = 'Lakefront Park District'"
sf data query --target-org "$ORG" -q "SELECT Name, Parent.Name FROM Account WHERE ParentId != null"
```
- Counts rise by 98 / 138 / 239 (or by fewer, if accounts were skipped).
- Open opportunities have close dates around the load date, not in 2026.
- Two accounts show a parent.
- `load-result.json` lists every created record.
- Account completeness, expect 0 incomplete accounts and the label `['Demo Scenario']`. Description is a long-text field and can't be filtered in SOQL, so the dry run is the final check: it should report `0 need updates`.
```bash
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Account WHERE Phone = null OR Type = null OR Industry = null OR NumberOfEmployees = null OR AnnualRevenue = null OR Website = null OR BillingStreet = null OR BillingCity = null OR BillingState = null OR BillingPostalCode = null OR BillingCountry = null OR ShippingStreet = null OR ShippingCity = null OR ShippingState = null OR ShippingPostalCode = null OR ShippingCountry = null"
sf sobject describe --sobject Account --target-org "$ORG" --json
sf data query --target-org "$ORG" -q "SELECT COUNT() FROM Account WHERE Id NOT IN (SELECT AccountId FROM Contact WHERE AccountId != null)"   # expect 0
python3 -I "${CLAUDE_SKILL_DIR}/complete_accounts.py" org "$ORG" --dry-run   # expect "0 need updates, 0 need a contact"
```

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first: this deletes records. Opportunities that have quotes, orders or contracts hanging off them, and any record referenced elsewhere, can't be deleted cleanly; leave those and tell the user.
1. Delete exactly what was loaded (the Ids in `load-result.json`), in this order: opportunities, then contacts, then accounts. Write each list as a CSV with an `Id` header:
```bash
for o in Opportunity Contact Account; do
  (echo Id; jq -r --arg p "$o:" 'to_entries[] | select(.key|startswith($p)) | .value' load-result.json) > "$o-ids.csv"
  sf data delete bulk --sobject "$o" --file "$o-ids.csv" -o "$ORG" --wait 10
done
```
2. Step 6 backfill: contacts it created are listed in `created-contacts.json` (delete them the same way, before the accounts). `before.json` holds every account's prior values: PATCH those values back on accounts you keep.
3. Step 5: set the Account Site label back in Setup > Rename Tabs and Labels (Singular `Account Site`, Plural `Account Sites`); this is not covered by any file.
4. Verify with the Verify counts: they should return to their pre-load numbers (Step 1).

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
