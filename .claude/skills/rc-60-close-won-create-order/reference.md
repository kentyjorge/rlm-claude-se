# rc-60-close-won-create-order: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### "Order Start Date can't be earlier than the contract's start date"
**Cause:** the quote was linked to a future-start contract before ordering. v4 clears `Quote.ContractId` first and links it afterwards.
**Fix:** use v4 + the align flow. Never link the quote before the order exists.

### The order shows today's date
**Cause:** expected for a few seconds. `createOrdersFromQuote` always dates the order today; the align flow re-dates it after commit.
**Fix:** reload. If it stays on today, read Order.Description (fault note) and check the align flow is Active and that the contract has `SourceQuoteId` = the quote.

### A renewal reused the old contract
**Cause:** v3 matched `Quote.ContractId`, which renewal quotes inherit from the old contract.
**Fix:** v4 (`fx_Quote_Contract_To_Match` ignores it for `OriginalActionType = Renew`).

### Renewal contract term is wrong
**Cause:** renewal quotes leave `RLM_TermMonths__c` / `RLM_EndDate__c` blank.
**Fix:** v4 derives the term from the latest term-defined line end.

### Opportunity amount or products didn't update
**Cause:** the background sync failed. See Order.Description: "Quote sync to opportunity failed: …".
**Fix:** click **Initiate Sync** on the quote (standard Quote action `QuoteToOpportunitySync`, already on `RLM_Quote_Record_Page`). Never set `Opportunity.SyncedQuoteId` by DML. After a sync, Opportunity-update flows run (e.g. `RRV_Opp_Synced_Quote_ARR` when RC-80 is installed).

### Picker shows several "Renewal Quote" entries
**Fix:** RC-62 v2.1 names renewal quotes "<Opportunity> - Renewal <start date>".

### Dates are a day off
**Cause:** the org's "today" uses the org time zone (Dec 16 while UTC was Dec 15).
**Fix:** take dates from the quote, never from the system clock, in scripts.

### Button missing, picker clicks ignored, or FlexiPage deploy errors
- Switch to the app that uses `{{OPP_FLEXIPAGE}}`.
- In automated tests, click the radio **label** text.
- Deploy pages at API 68.0.

## Verified upstream (Release 264)
- **Read quote values before the order is activated.** After activation, a full reprice (Force) of a **renewal** or **cancellation** quote set its line and quote totals to 0 in upstream tests. Amend-add and Evergreen reductions were unchanged; ramped quotes and other amendment shapes are untested, so treat them the same way. Close Won & Create Order never reprices after activation; keep it that way.
- **Read-back:** before activating, record the values: `sf data query -o "$ORG" -q "SELECT Id, GrandTotal, TotalAmount FROM Quote WHERE Id = '<QUOTE_ID>'"`. After activation, the order total must equal the quote total you recorded.
- Source: Revenue Cloud Base Foundations (Apache 2.0), asset lifecycle changes, reviewed 05fd64ac.

## Notes and caveats
- **No approval gate by default.** Approve the quote first. Turn the gate on with `APPROVAL_FIELD`.
- **1-year renewal everywhere:** RenewalTerm2 = 1 + Annual = one pricing term of the line's selling model (1 year for Term Annual).
- `CONTRACT_HEADER_ONLY`: no contracted prices. **PricingSource** isn't set (the org's own contract flow uses `LastTransaction`).
- The reuse path overwrites StartDate, ContractTerm and the renewal fields on the open contract.
- Contracts created from the quote give the asset ↔ contract links (`AssetContractRelationship`) that **RC-64.1** Amend All Assets needs (proven in the source demo org).
- Amendments are out of scope: the align flow skips orders whose quote has no contract of its own.

## Version history
- **v4 (Dec 15, 2026):** contract starts on the quote start (the v3 "start today" rule is removed); term from the latest line end for renewals; renewals always get a new contract; the quote isn't linked before ordering; the confirm screen shows dates; new align flow (re-date + link + sync).
- v3 (Dec 14): contract create/reuse/activate inside the action; 1 / Annual; approval gate optional.
- v1: approval gate; stopped without an activated contract.
