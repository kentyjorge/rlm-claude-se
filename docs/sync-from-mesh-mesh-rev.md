# Syncing from mesh-mesh-rev

The recipe library originates in the mesh repo (`mesh-mesh-rev`, read-only here). The Claude layout (skills, subagents, ledger CLI) is maintained in this repo. The last reviewed mesh revision and RC-00 version are in `docs/sync-state.json`.

## Procedure
1. Pull the mesh repo first (`git -C <mesh> pull --ff-only`). Never edit it.
2. Diff against the recorded revision: `git -C <mesh> diff --stat <reviewed>..HEAD -- recipes knowledge`. Read the RC-00 `recipe.md` release notes and registry `version`.
3. Work on a branch named `sync/mesh-mesh-rev-<version>`. Do not commit to `main`; do not touch `private/`.
4. RC-00: run `python3 -I scripts/sync_rc00.py registry <mesh>/recipes/rc-00-*/ --out FILE` and `... files <mesh>/recipes/rc-00-*/` to regenerate the registry and the mechanical files (templates, scripts, click path files). Review the diff.
5. Recipes and knowledge: convert per the rules below (other areas own these in a multi-agent sync).
6. Update `docs/verification.md` (new skills: not run, draft, untested) and `docs/sync-state.json`.

## Conversion rules
- `recipe.md` becomes `SKILL.md` with front matter (`name`, `description`); extra material goes in `reference.md`.
- `.txt`-suffixed scripts get real extensions (`.py.txt` to `.py`).
- `{{ORG_ALIAS}}` becomes `"$ORG"`; API `68.0` in commands becomes `$API_VERSION`. Never hard-code an org alias.
- Sections: Prerequisites, Preflight, Build, Verify, Undo. Undo stays "draft, untested". Do not mark anything verified.
- Mesh paths: `/workspace/shared/revcloud-demo` to `.demo`; `/workspace/A#` to `.demo/A#`; `.refs/<slug>` to `.claude/skills/<dir>`.
- Knowledge ids follow mesh numbering. Claude-only content gets a new id (the former usage setup guide is RC-K30).
- Customer-neutral names only; scan with `rg -n "Keeper|CEC|Blue Mantis|Visual Edge|Entrata|KPCustomer|\{\{ORG_ALIAS\}\}"`.

## Claude-specific tailoring that must stay
- The ledger CLI (`scripts/demo_state.py`), gates and phase names (add new phases to `GATE_PHASES` and `state-ledger.template.json`).
- Subagents `.claude/agents/demo-a1..a5-*.md` and `/demo-build`; the `NEEDS:` protocol and the `requests[]` ledger entries.
- Use AskUserQuestion at conflicts and before anything destructive (deletes, deactivations, destructive deploys, overwriting existing flows); subagents raise a `decision` request instead.
- Claude `_about` and `knowledgeResolution` in the registry, the `.demo/secrets/` convention, the `$ORG` and `$API_VERSION` settings.
- Mesh owner assignments are authoritative (for example RC-24 is run by A4 after RC-67; A2 only refreshes rating tables).

## Hard rules to preserve
Contract before order; self-org auth provider is always `RevCloud` (only RC-10 creates callout credentials); no direct QuoteLineItem/OrderItem DML; never write the standard `Quote.EndDate` (use `RLM_EndDate__c` and `RLM_TermMonths__c`); one owner per shared component; no reprice after activation of renewal or cancellation quotes; AI tools and playbooks change together (RC-K29).

## Lints (run after every sync)
- `python3 -I scripts/lint_skills.py` (includes the registry `tools` pairing check from RC-K29 section 4.5: each tool has a playbook row, each `rca_*` tool has one owning recipe; mesh has no script for it)
- `python3 -I scripts/check_placeholders.py`
- `python3 -I tests/test_orchestrator_dry_run.py`
