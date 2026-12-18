# rc-24-usage-rating-run: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| Rated amount is 0 and journals stay *Pending* | The period was orchestrated (by hand or by the daily run) before usage was recorded. It can't be reopened: rebuild the asset on a fresh account |
| Summary *In Progress*, no rating | Usage was booked into the current period |
| Rates are the undiscounted anchor rate with a commitment sold | The commitment wasn't linked to the anchor (`UsageCmtAssetRelatedObj`), or its rate table wasn't refreshed (RC-K2 wait rule) |
| `OverageAmount` 0 but the rated summary is non-zero (no commitment) | A known liable-summary procedure issue in some builds. Check before relying on billing amounts |

## Cleanup
Usage records have circular delete constraints, and closed periods can't be reopened. Treat the asset and its usage as permanent demo history. Use a fresh account for a re-run.

## Notes
- Next steps: invoice the overage through billing (RC-84 / RC-K19), and show it in RC-80's usage revenue view.
- Rating concepts (rate cards, tiers, waterfall, drawdown): RC-K20.
- Source: adapted from Salesforce Revenue Cloud Base Foundations (Apache 2.0), usage consumption and rate management, reviewed 05fd64ac. Rewritten for this recipe.
