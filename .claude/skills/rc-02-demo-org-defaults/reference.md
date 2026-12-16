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

## Version history
- **v1.1 (Dec 15, 2026):** D-06 pricing procedure rank = version (rule of thumb after a V2 left on rank 1 broke partner pricing).
- **v1.0 (Dec 15, 2026):** D-01 to D-05 captured from demo-org.
