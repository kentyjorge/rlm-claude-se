# rlm-claude-se

Claude Code skills, subagents and a `/demo-build` command for building Revenue Cloud (RLM) demos
end to end on a Salesforce org. Targets API 68.0 (Winter '27).

## Use

1. Install the Salesforce CLI and sign in to your org.
2. Put the org alias in `.claude/settings.local.json` (git-ignored): `{"env":{"ORG":"<alias>"}}`, then restart the session.
3. Run `/demo-build`. The orchestrator (`rc-00-demo-orchestrator`) shows a recipe menu, takes intake, then dispatches the specialist subagents in waves. Each recipe is also a standalone skill (`rc-NN-*`).

The library is periodically synced from the mesh source; the repeatable procedure and last reviewed revision are in `docs/sync-from-mesh-mesh-rev.md` and `docs/sync-state.json`.

## Layout

- `.claude/skills/rc-NN-*/`: one skill per recipe (`SKILL.md`, optional `reference.md`, metadata, Apex, flows, scripts).
- `.claude/agents/demo-a1..a5-*.md`: specialist subagents. `.claude/commands/demo-build.md`: the entry command.
- `knowledge/`: on-demand reference docs, indexed in `knowledge/INDEX.md`.
- `scripts/`: shared tooling (`check-org.sh`, `demo_state.py`, lints). `tests/`: orchestrator dry run.
- `docs/verification.md`: live-verification status (nothing is marked verified without a live-org run).

See `CLAUDE.md` for the hard rules and conventions every skill follows.
