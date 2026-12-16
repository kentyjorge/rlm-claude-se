# rc-22-partner-pricing: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting
| Symptom | Cause | Fix |
|---|---|---|
| `duplicate value found: CalculationProcedureId duplicates value on record …0k1…` | A leftover runtime `CalculationProcedureVersion` (an earlier V2 whose design-time version was deleted) | Step 0 check; back it up, then disable and delete it in Apex with the user's OK |
| Retrieved V1 says `Inactive` but it's running | Status sources disagree | Check all three (Step 0); redeploying the V1 backup as Active also fixes the metadata status |
| `LatestVersionSnapshotId not found` | Intermittent on new versions; the old "delete the Draft V2" workaround didn't help in demo-org | Step 7 sequence (keep the Draft V2) |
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

## Notes
- **Amount-based partners:** write `AdjustmentType = 'Amount'` rows and add a matching branch to the `PartnerUnitPriceCalc` formula.
- The step names avoid V1's existing `ListContainer` (the old RC-22 steps file used it).
- RC-50's QB_Customer_Quote prints the Partner line when `Quote.PartnerAccountId` is set; RC-K7 §5 has the QuantumBit partners.

## Version history
- **v2.1 (Dec 15, 2026):** rank = version rule. The builder sets V2 to rank 2; a shared rank is treated as an error with a fix, not as harmless. The captured reference now shows V2 at rank 2. Rank check added to Step 7; RC-02 D-06 covers all pricing procedures.
- **v2 (Dec 15, 2026):** end to end and on by default: recipe mapping, V2 builder (proven against demo-org), activation by deploy with the tested fallback, leftover-runtime-version and status checks, routing guidance, both test paths, and undo. Folds in the "Partner Pricing End to End" guide (admin org, Dec 14).
- v1: table + rows quick setup; pricing wiring optional and unverified.
