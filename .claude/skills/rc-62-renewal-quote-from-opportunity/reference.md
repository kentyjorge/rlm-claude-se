# rc-62-renewal-quote-from-opportunity: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: "All assets in a request must have values for RenewalTermUnit and RenewalTerm"
A bundle child or related item pulled in by the platform has a blank term. The flow only offers assets with both fields set, but the platform adds bundle children itself. Deploy the optional flow and run the Step 4 backfill.

### Issue: "No Renewable Assets"
Possible causes:
- the opportunity has no products;
- no account asset for those products is lifecycle-managed with both renewal-term fields set;
- every candidate asset's lifecycle end date has passed.

Run the Step 1 asset query and the dry run to see which condition fails.

### Issue: An expected asset isn't listed
It may be:
- a bundle child (it's renewed through its parent);
- missing `RenewalTermUnit`;
- past its `LifecycleEndDate`;
- on a product that isn't on the opportunity.

### Issue: The button doesn't appear
Possible causes:
- the opportunity's Type is New Business (by design);
- the page isn't the one assigned to the app, profile or record type;
- the page uses a classic highlights panel (see Step 5).

### Issue: Error screen after clicking Next
The error screen shows the platform message from `initiateRenewal`. Common causes:
- the asset is already in an open renewal or amendment;
- the selling model doesn't support renewal;
- the running user lacks Revenue Cloud permissions.

### Issue: "The renewal quote was created but could not be linked to this opportunity"
The quote exists, but setting OpportunityId failed, usually because of a validation rule or automation on Quote. The error screen links to the quote. Set its Opportunity by hand, then fix the rule.

## Version history
**v2.1 (15 Dec 2026):** renewal quotes get a real name, "<Opportunity> - Renewal <start date>", instead of the platform default "Renewal Quote". The RC-60 Close Won quote picker shows quote names, so several renewals had looked identical. Added `Get_Renewal_Quote` and `fx_Renewal_Quote_Name`; `Update_Quote_Fields` sets `Name`. The flow file and `gen_flow.py` both carry the change. Validate-only deploy passed in the source demo org; not deployed live.

**v2 (11 Dec 2026), the version in this recipe.** Hardening of the original flow:

| # | v1 behavior | v2 change |
|---|---|---|
| 1 | Read every Bundle `AssetRelationship` org-wide and looped over them for each asset | Looks up only the relationships for this account's candidate assets |
| 2 | Nested loops (assets × opportunity products × relationships) | Product IDs collected once; a single query with `Product2Id In`; single-level loops only |
| 3 | Offered assets filtered only by account and `RenewalTerm` | Also requires HasLifecycleManagement, `RenewalTermUnit`, and a lifecycle end date that hasn't passed |
| 4 | The rep's ticks in the table were **ignored**; all listed assets were renewed | All rows are pre-selected; only the ticked rows are renewed (at least 1 required) |
| 5 | No fault handling on the quote link step | Fault path to the error screen, which still links to the quote |
| 6 | No duplicate protection | Warning on the confirmation screen when the opportunity already has quotes |
| 7 | Screens said "renewal order" | Wording corrected to "renewal quote"; the table shows Renewal Term and Unit |

**v1** is the version in the recipe "RLM Renewals, Amendment Upsell & Quote Date Sync".

## Verified upstream (Release 264)
- **Price the renewal quote before ordering, and never reprice it after the order is activated.** Upstream tests saw renewal totals drop to 0 after a post-activation Force reprice.
- Renewal lines keep their unit price on `QuoteLineDetail` rows; the parent `QuoteLineItem.UnitPrice` is null. One-time lines have no term and don't come back on a renewal. Term Defined bundles renew in place. Evergreen components return as No Change at quantity 0.
- **Read-back:** `sf data query -o "$ORG" -q "SELECT Id, GrandTotal FROM Quote WHERE Id = '<RENEWAL_QUOTE_ID>'"` (record it before ordering), plus the `QuoteLineDetail` query from RC-61.
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes
- `initiateRenewal` uses the asset's current state and the org's renewal pricing settings. Uplift and price-revision behavior is configured separately and is outside this recipe.
- The duplicate check counts every quote on the opportunity, not only renewal quotes. It warns but does not block.
- For amendment upsell opportunities, renewal-opportunity product sync and quote date sync, see the recipe **RLM Renewals, Amendment Upsell & Quote Date Sync**. Its copy of this flow is v1.
