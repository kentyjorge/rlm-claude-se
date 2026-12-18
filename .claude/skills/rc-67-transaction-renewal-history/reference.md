# rc-67-transaction-renewal-history: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0), reviewed 05fd64ac. Knowledge: asset lifecycle rules (where prices land, credits, top-level assets) are in K21 (asset lifecycle in depth) in the mesh numbering.

## Verified upstream (Release 264)
Validated run (QuantumBit admin demo org, Dec 18 2026): 10 orders and 11 activated assets across 7 accounts, 2 assets in each renewal window.

| Window | Assets | End date | Example |
|---|---|---|---|
| ≤30 days | 2 | 2027-01-02 | Acme · Additional Flows (MRR 2,000) |
| 31–60 days | 2 | 2027-02-01 | Apex Dynamics · Additional Messages (MRR 2,500) |
| 61–90 days | 2 | 2027-03-03 | Infinitech · QB DataGraph (MRR 2,083) |
| 91+ days | 2 | 2027-05-17 | Global Media · Additional Flows (MRR 2,000) |
| New business | 3 | 2027-10/11 | Infinitech multi-line (qty 2), Apex Dynamics · API Gov (qty 3) |

## Rules (Release 264)
- **Never insert `Asset` rows directly.** Use the quote → order → activation path, so lifecycle dates, state periods and actions are platform-derived. Direct quote-line DML also skips pricing.
- **Line fields depend on the selling model:** One-Time lines take no billing frequency and no end date; Evergreen lines take no end date; Term Defined lines need a billing frequency and an end date.
- **Billing frequency must equal the pricing term** unless the billing treatment allows changing it (`CanChangeBillingFrequency`). The recipe matches them (Term Annual → Annual).
- **Place Sales Transaction can return HTTP 200 with per-record errors and still create the quote.** The script checks `errorResponse`/`isSuccess` and confirms the quote has lines.
- **Wait for pricing to settle** before ordering ("calculation status of the quote is invalid") and before activating.
- **Activation fails without a shipping address and a contact** on the account.
- Don't reprice these orders after activation (see the RC-60/61 Tier 1 rule).

## Notes
- **Renewal opportunities appear automatically.** After activation, the QuantumBit renewal flow (`RLM_CreateUpdateRenewalOpportunities`, triggered after assets are created) created one "‹Account› – Renewal – ‹end date›" opportunity (Type *Existing Business*) per account and end date. RC-62's Renewal Quote action runs straight from these. Two orders with the **same** account and end date can each create their own renewal opportunity, so spread a plan's items across different end dates per account (as the example plan does) or check for duplicates afterwards.
- Feeds: RC-61/62 (renewal quotes against the ≤30 and 31–60 assets), RC-63/64/64.1 (amendments), RC-80/81/83 (dashboards and timeline), RC-84 (billing from the activated orders).
