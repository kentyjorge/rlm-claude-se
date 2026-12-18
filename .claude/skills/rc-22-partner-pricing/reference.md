# rc-22-partner-pricing: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting
| Symptom | Cause | Fix |
|---|---|---|
| `duplicate value found: CalculationProcedureId duplicates value on record …0k1…` | A leftover runtime `CalculationProcedureVersion` (an earlier V2 whose design-time version was deleted) | Step 0 check; back it up, then disable and delete it in Apex with the user's OK |
| Retrieved V1 says `Inactive` but it's running | Status sources disagree | Check all three (Step 0); redeploying the V1 backup as Active also fixes the metadata status |
| `LatestVersionSnapshotId not found` | Intermittent on new versions; the old "delete the Draft V2" workaround didn't help in the source demo org | Step 7 sequence (keep the Draft V2) |
| `You can't update the expression set version … because it's active` | Deploying content for, or Inactive status onto, a version that's still active | Deactivate by record update first (Step 7.3); never redeploy an active version's content |
| Partner fields empty though V2 shows active | V2 activated by record update | Undo 2–3, delete V2, redeploy V2 Active (Step 7), sync, wait, new quote |
| `PartnerDiscountPercent` = 10 instead of 30 | Quote routed to `RLM_PRM_DISTI_Pricing_Procedure` (partner has a billing address) | Step 1b partner, or add the steps to the DISTI procedure |
| Loader `newRows=0` and `BLOCKED: … referenced in these expression set versions` | A procedure version references the table | *Adding partners later* |
| `Property 'dataType' not valid in version 66.0` | API version | `--api-version 68.0` |
| `DML not allowed on PricingRecipeTableMapping` | Not writable from Apex | Record API |
| `price book entry currency code is different …` | Non-USD price book entry | Filter `CurrencyIsoCode='USD'`; set it on the quote |
| Prices unchanged right after the sync | The sync is asynchronous | Wait 60–70 s; place a **new** quote |
| `Required field is missing: startDate` | Table version without startDate | Keep `<startDate>` |
| Pricing errors after V2 is activated; `Assign a unique rank …` or `1 rank is already in use` | V2 has the same rank as V1 (rank copied from V1 by an older builder or by hand) | Set `Rank = VersionNumber` on V2 (record update or Setup); RC-02 D-06 does it org-wide |

## Verified upstream (Release 264)
- **The refresh returns before the tables are fresh.** After a decision-table refresh (or Sync Pricing Data), upstream saw tiered, bundle-adjustment and cost tables stay stale for about 3 minutes. A quote priced about 30 seconds after the refresh "finished" got empty volume and cost lookups, with no error raised. **Don't price until the tables your pricing reads are done.**
- **Wait rule.** Note the time T0 just before you start the refresh. Then poll until **every** table your pricing reads meets both conditions:
  - the later of `LastSyncDate` and `LastIncrementalSyncDate` is after T0;
  - `RefreshStatus = 'Completed'`, with the same stamp on two polls about 30 seconds apart.

  Stop and report:
  - if a table is missing or inactive;
  - if `Failed` or `CompletedWithWarnings` appears once the stamp is after T0;
  - if a table hasn't met both conditions about 10 minutes after the last refresh request. Normal is 3–4 minutes.
  ```bash
  sf data query -o "$ORG" -q "SELECT DeveloperName, Status, RefreshStatus, RefreshFailureReason, LastSyncDate, LastIncrementalSyncDate FROM DecisionTable WHERE DeveloperName IN ('<table1>','<table2>')"
  ```
- A "stale" check alone isn't enough. It can pass mid-refresh, because a deleted source row or a "not comparable" table never reads as stale.
- **Rating, qualification and tax tables have no runtime refresh.** After editing their setup data, refresh them explicitly (Decision Table Manager → refresh stale only) and wait the same way.
- For partner pricing, wait on `Partner_Price_Adjustment_Matrix`'s table **and** the default pricing procedure's tier or cost tables before the TEST step. This complements D-06 (rank = version): refresh, wait, then reprice.
- Source: Revenue Cloud Base Foundations (Apache 2.0), decision tables, reviewed 05fd64ac.

- **Change a new version, Simulate it, then promote it.** Never edit the active shipped version in place.
- **Element order rules** (some combinations are rejected at save, others save but misbehave):
  - Pricing Setting comes first, once.
  - After a DDS element only Aggregate Price and Rounding may follow, so no formula-based step goes after DDS.
  - Aggregate Price comes after DDS when there is one.
  - Derived Price and DDS never share a procedure.

  Our partner steps sit before any DDS or aggregate step; keep them there.
- Source: Revenue Cloud Base Foundations (Apache 2.0), pricing procedures, reviewed 05fd64ac.

## Notes
- **Amount-based partners:** write `AdjustmentType = 'Amount'` rows and add a matching branch to the `PartnerUnitPriceCalc` formula.
- The step names avoid V1's existing `ListContainer` (the old RC-22 steps file used it).
- RC-50's QB_Customer_Quote prints the Partner line when `Quote.PartnerAccountId` is set; RC-K7 §5 has the QuantumBit partners.

## Version history
- **v2.1 (Dec 15, 2026):** rank = version rule. The builder sets V2 to rank 2; a shared rank is treated as an error with a fix, not as harmless. The captured reference now shows V2 at rank 2. Rank check added to Step 7; RC-02 D-06 covers all pricing procedures.
- **v2 (Dec 15, 2026):** end to end and on by default: recipe mapping, V2 builder (proven against the source demo org), activation by deploy with the tested fallback, leftover-runtime-version and status checks, routing guidance, both test paths, and undo. Folds in the "Partner Pricing End to End" guide (admin org, Dec 14).
- v1: table + rows quick setup; pricing wiring optional and unverified.
