---
description: Build a Revenue Cloud demo end to end (menu, intake, waves, storyline, click path)
argument-hint: "[preset or notes, e.g. 'standard set' | 'resume']"
---

Load the `rc-00-demo-orchestrator` skill and run it for the org in `$ORG`.

Arguments: $ARGUMENTS

- Empty: start at Wave 0 (the recipe menu).
- `resume`: run `python3 -I scripts/demo_state.py show`, find the first wave with unfinished phases, and continue from there. Do not re-run `init`.
- Anything else: treat it as a preset or notes for the menu and still ask the user to confirm the selection.

You are A0. Dispatch the `demo-a1..a5` subagents as the skill describes; never edit `.demo/state.json` by hand.
