# rc-11-pst-commit-layer: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting

### Issue: Bundle components not created, or the quote is not priced, after inserting QuoteLineItem directly
**Cause:** Direct DML bypasses bundle expansion and the pricing procedure, and stamps `ValidationResult = TransactionIncomplete`.
**Fix:** Write lines only through PST (`commitWithExpansion` / `commitConfigured`). After any unavoidable direct DML, call `RLM_PlaceSalesTransaction.revalidate(headerId)`.

### Issue: Duplicate component lines after saving a configurator result
**Cause:** Configuration FORCE on an already-expanded tree re-runs configuration rules, which re-add required components (confirmed live).
**Fix:** Use `commitConfigured` (configuration SKIP) for any fully built tree.

### Issue: `END_DATE_MISSING` or "BillingFrequency can't be null" with configuration SKIP
**Cause:** Date, term, and billing derivation only runs under configuration FORCE.
**Fix:** The graph builder sets start date, end date, term, and billing frequency per line explicitly. Keep that logic if you modify the builder.

### Issue: "No quote found in the record list."
**Cause:** PST requires the header in every graph.
**Fix:** Always include a header PATCH (empty field map is fine) as the first record.

### Issue: Custom fields silently not saved through a PST PATCH
**Cause:** PST PATCH is a pricing operation and drops non-pricing custom fields (confirmed live).
**Fix:** Write those fields with DML `as user`, then call `revalidate(headerId)` and ignore its Result.

### Issue: Order lines missing start date or billing frequency
**Cause:** OrderItem uses `ServiceDate` and `BillingFrequency2`, not the Quote field names.
**Fix:** Always resolve field names through `header.schema` (`RLM_SalesTransactionHeader.schemaFor`). Never hardcode them.

### Issue: Ramp segment lines missing or rejected
**Cause:** RampIdentifier and SegmentIdentifier were written manually, or the target group is not `IsRamped`.
**Fix:** Never write those fields; `commitRampAdd` lets the platform stamp them. v1 of the configured-tree path commits to the current segment only.

## Notes
- All reads are WITH USER_MODE and PST performs DML as the user. Don't add SOQL or DML inside loops in callers.
- `MAX_EMITTED_LINES = 200` caps one graph. Split larger operations.
- Reference-token pattern: create the parent with ref `refLine0`, then point a child's field at `@{refLine0.id}` in the same graph.
