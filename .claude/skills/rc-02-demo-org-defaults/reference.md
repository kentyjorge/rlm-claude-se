# rc-02-demo-org-defaults: reference

Moved out of SKILL.md to keep it short. Read on failure or for background.

## Troubleshooting
| Symptom | Fix |
|---|---|
| Deploy fails with "Can't find <field>" on a page | The tool skips missing fields for line-table columns and detail fields; for other components, add the field first or remove it from the reference |
| A default shows SKIP | The org lacks a required field (older template). Create it first, or accept the skip |
| Buttons from another recipe disappeared | They can't: the tidy only reorders and adds. Check the backup in `backup/<timestamp>/` and redeploy it |
| FlexiPage deploy fails on an unrelated component attribute | Deploy at API 68.0 (the tool does) |
| D-06 reports `skipped (clash)` | Two versions of one procedure need each other's rank. Fix them in Setup › Pricing Procedures (move one to a free rank first), then re-run `check --only D-06` |
| D-06 `failed` on an active version | The org refused the rank change. Set it in Setup › Pricing Procedures › the version › Rank |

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
- Source: Revenue Cloud Base Foundations (Apache 2.0), decision tables, reviewed 05fd64ac.

## Version history
- **v1.1 (Dec 15, 2026):** D-06 pricing procedure rank = version (rule of thumb after a V2 left on rank 1 broke partner pricing).
- **v1.0 (Dec 15, 2026):** D-01 to D-05 captured from the source demo org.
