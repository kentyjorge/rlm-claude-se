# rlm-claude-se

Revenue Cloud (RLM) demo-build recipes as Claude Code skills, subagents and a `/demo-build` command.

## Hard rules (from RC-00; apply to every recipe)

1. Create the contract before the order. Never create an order from a quote until a contract linked to that quote (`Quote.ContractId` or `Contract.SourceQuoteId`) is Activated.
2. The self-org auth provider is always `RevCloud`. Only RC-10 creates callout credentials (Connected App, Auth Provider, `SelfOrgOAuthEC`, `SelfOrgNC`, `SelfOrg_OAuth_Callout_Access`). Every other recipe reuses them.
3. Write quote and order lines only through Place Sales Transaction (RC-11 helpers or the sales-transaction APIs). No direct QuoteLineItem/OrderItem DML.
4. Never write the standard `Quote.EndDate`. Use `Quote.RLM_EndDate__c` and `Quote.RLM_TermMonths__c`.
5. One owner per shared component and per field; other recipes skip their copies.

## Conventions (every skill follows these)

- **Target org:** skills use `"$ORG"` (never a hard-coded alias). Set it in git-ignored `.claude/settings.local.json` as `{"env":{"ORG":"<alias>"}}` (restart the session) or prefix a command with `ORG=<alias>`. Always pass `-o "$ORG"` / `--target-org "$ORG"`.
- **API version:** pinned once in `.claude/settings.json` as `API_VERSION` (68.0). Skills use `$API_VERSION` for `--api-version`, `sourceApiVersion` and `/services/data/v$API_VERSION/` paths.
- **Skill layout:** Prerequisites, Preflight (read-only on the org; starts with `bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"`), Build, Verify, Undo, then Troubleshooting in `reference.md`.
- **Asking the user:** use AskUserQuestion at conflicts and before anything destructive (deletes, deactivations, destructive deploys, overwriting existing flows).
- **Undo:** marked *tested* only when run on a live org; otherwise *draft, untested*.

## Layout

`private/` is git-ignored: customer-specific material (see `private/README.md`). Never commit it.

- `.claude/skills/rc-NN-*/SKILL.md` (+ `reference.md`, companion files); `.claude/skills/rc-00-demo-orchestrator/` (orchestrator; menu, registry, spec templates, A0 playbook); `knowledge/` reference docs, read on demand via `knowledge/INDEX.md` (never preload).
- `.claude/agents/demo-a1..a5-*.md`: specialist subagents. `.claude/commands/demo-build.md`: `/demo-build [preset|resume]`.
- `scripts/demo_state.py`: locked ledger CLI (`.demo/state.json`, gates, browser lock); `scripts/check-org.sh`: read-only preflight.

| Agent | Owns |
|---|---|
| A1 foundation | RC-10, RC-11 (G1) |
| A2 catalog-pricing | RC-20–22, RC-23 (draft); sole runner of pricing sync / index rebuild (G2, G2b, G2c) |
| A3 quote-experience | RC-30–36, RC-50–52 |
| A4 lifecycle | RC-01, RC-60–64, RC-67, RC-84, RC-24 (usage rating run, after RC-67), RC-80–83, storyline (G3) |
| A5 deal-desk | RC-40, RC-41, RC-42 (draft), RC-43 (G4) |

Subagents cannot ask the user: they set their phase `blocked`, add a `requests[]` entry and end with `NEEDS: ...`; the orchestrator asks and re-dispatches.

## Status

- Skills, agents, command, ledger CLI, knowledge index and lints are in place. Run `python3 -I scripts/lint_skills.py`, `scripts/check_placeholders.py` and `tests/test_orchestrator_dry_run.py` after changes.
- Undo sections are drafts (only RC-22's was run live). No recipe is verified on a live org yet: see `docs/verification.md`.
- Library synced from the mesh source (RC-00 v2.9): see `docs/sync-from-mesh-mesh-rev.md` and `docs/sync-state.json` before syncing again.
- Customer-specific material belongs in git-ignored `private/`.

Do not mark a recipe verified without a live-org run.
