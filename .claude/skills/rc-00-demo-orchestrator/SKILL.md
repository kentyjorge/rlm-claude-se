---
name: rc-00-demo-orchestrator
description: "Use when the user wants to build a full Revenue Cloud demo end to end (menu of recipes, intake, waves, gates, storyline, click path). Orchestrates the rc-NN skills through subagents; use /demo-build to start. Not for installing a single recipe (use that rc-NN skill directly)."
---

# RC-00 Orchestrator · Revenue Cloud Demo Master Runbook (Multi-Agent) v2.9.1

## Overview
This master recipe builds most of a Revenue Cloud (RCA / RLM) demo. It chains the RC-numbered recipe library and runs it with you as orchestrator (A0) and five specialist subagents (A1–A5):

> Demo data → Foundation → Catalog & Pricing → Quoting → Deal Desk → Documents → Order & Lifecycle

**How a run works:**
1. A0 (the main session) shows you a **recipe menu**: pick a preset, then tick or untick recipes by group.
2. A0 adds the hard dependencies, checks that every chosen recipe's folder exists in the repo, and asks you to confirm.
3. A0 freezes a single demo spec (`demo-spec.json`) and a shared ledger (`.demo/state.json`, written only through `scripts/demo_state.py`).
4. The specialists run in dependency-ordered waves. Each wave is unlocked by gates that close only when concrete checks pass.

Every child recipe runs **as written**. This runbook decides who runs what, when, with which inputs, and how success is proven.

### Hard rules (all agents, every run)
1. **The contract is always created before the order.** No agent, scene or script creates an order from a quote until a contract linked to that quote (`Quote.ContractId` or `Contract.SourceQuoteId`) is **Activated**.
2. **The self-org auth provider is always `RevCloud`.**
   - Only RC-10 creates callout credentials: Connected App `RevCloud`, Auth Provider `RevCloud`, External Credential `SelfOrgOAuthEC`, Named Credential `SelfOrgNC`, permission set `SelfOrg_OAuth_Callout_Access`.
   - RC-10 is needed only by RC-31 and RC-41 (and RC-30 in callout mode). RC-30 prices in-org by default (v2.2).
   - Every other recipe reuses that stack. Never create another auth provider.
3. **Quote and order lines are written only through Place Sales Transaction** (RC-11 helpers or the sales-transaction APIs). Never use direct QuoteLineItem/OrderItem DML.
4. **Never write the standard `Quote.EndDate`.** Use `Quote.RLM_EndDate__c` and `Quote.RLM_TermMonths__c`.
5. **One owner per shared component and per field.** Other recipes skip their copies (see "Ownership maps").
6. **Conflicts and destructive steps need the user.** Use AskUserQuestion at conflicts and before anything destructive (deletes, deactivations, destructive deploys, overwriting existing flows). Subagents cannot ask; they raise a `decision` request and end with `NEEDS:`, and A0 asks.
7. **Tools and playbooks change together (RC-K29).** Every MCP tool has a playbook row, each `rca_*` tool is owned by exactly one recipe (registry `tools`), and `lint_skills.py` checks the pairing.

v2.9 adds RC-23 (draft), RC-24, RC-36, RC-42 (draft), RC-67 and RC-84; knowledge RC-K19, K20, K21 and K29 (the former Claude-only usage guide is now RC-K30); a `skills` field on each registry entry; and the Tier 1 skill catalogue (`skillsCatalog`, S1-S20). v2.9.1 records that `rca_repriceQuote`'s class ships with RC-30 (`classRecipe`) and registers `rca_buildGuidedQuote` as a planned tool (RC-K29 section 4.6); the last customer leftovers are renamed (K5, RC-52 `DEMOCAT-*`). Hard rules 33-36 and revised rules 6 and 20 are in `reference.md`.

### Files in this skill
| File | Purpose |
|---|---|
| `a0-playbook.md` | A0's own playbook: menu, intake, wave control, end-to-end check, Click Path |
| `menu.md` | Exact wording and logic of the run-time recipe menu |
| `recipe-registry.json` | Machine-readable catalogue: RC id, name, folder, owner, wave, menu group, presets, `requires`, `skills`, placeholder → spec map, outputs, checks; plus `skillsCatalog`, `knowledgeSkills`, `tools` (RC-K29 pairing) |
| `demo-spec.template.json` / `demo-spec.example.json` | The single input / a complete worked example |
| `intake-mapping.template.md` | Intake mapping template and read-back convention (customer answers to spec fields) |
| `state-ledger.template.json` | Schema of the shared ledger (`scripts/demo_state.py init` creates it) |
| `placeholder-map.md` | Token tables for every recipe, plus the rename policy |
| `demo-script.template.md` | Presenter narrative ("Say" lines); the clicks live in the Click Path workbook |
| `gap-backlog.md` | Open and closed gaps, known issues |
| `click-path-scenes.md`, `build_click_path.py`, `click-path.capture.example.json` | Click Path walk, workbook generator, example capture |
| `preflight.py` | Read-only presenter check: PASS/WARN/FAIL per demo dependency |
| `org_truth.py` | Wave 0 read-only org check, written to `spec.orgTruth` |
| `refresh_pricing.py` / `rebuild_index.py` | Pricing sync + decision tables; search index (A2 only) |
| `reference.md` | Recipe library, org prerequisites, ownership maps, cross-recipe rules, troubleshooting |

Specialists live in `.claude/agents/demo-a1-foundation.md` … `demo-a5-deal-desk.md`. They carry the per-wave steps, so this file does not repeat them.

## Agents, waves and gates
| Agent (`subagent_type`) | Mission | Recipes | Opens |
|---|---|---|---|
| A0 (you, the main session) | Menu, intake, preflight, ledger, wave control, end-to-end check, Click Path, demo script | RC-02 page tidy | G0, DONE |
| `demo-a1-foundation` | RevCloud credential stack, PST layer | RC-10, RC-11 | G1 |
| `demo-a2-catalog-pricing` | Catalog, level pricing, bundles + CML, usage, partner pricing; **sole owner of pricing sync and index rebuild** | RC-20, RC-21, RC-22, RC-23 (draft) | G2, G2b, G2c |
| `demo-a3-quote-experience` | Guided quote, ramps, custom PLP, line editor, proposal document | RC-30–36, RC-50/51/52 | none |
| `demo-a4-lifecycle` | Seed data, lifecycle flows, Renewal Quote v2, Close Won + contract + order, asset groups, storyline, dashboards | RC-01, RC-60–64, RC-80–83, RC-67, RC-84, RC-24 | G3 |
| `demo-a5-deal-desk` | Clauses, approval tools, Approve in Slack | RC-40, RC-41, RC-43, RC-42 (draft) | G4 |

```
W0  A0  menu → intake → preflight → ledger                                    → G0
W1  A1  defaults → RC-10 (if RC-31/41) → RC-11                               → G1      } parallel
    A4  RC-01 → RC-61 flows + fields → RC-62 → RC-60 → RC-63/64               (phases A4-*) }
    A2  RC-20 → bundles/CML (RC-23 draft) → RC-21 → RC-22 (after A4-seed-baseline) → sync   → G2, G2b, G2c }
W2  A3  RC-30 → RC-31 → RC-32 → RC-35 → RC-36 → proposal                                       } parallel
    A5  RC-40 → RC-41 → RC-42 (draft) → RC-43 (browser)                                   → G4      }
W3  A4  storyline → RC-67 → RC-84 / RC-24 (optional) → dashboards            → G3
W4  A0  RC-02 page tidy → end-to-end check → Click Path → demo script       → DONE
```
RC-24 is run by A4 after RC-67 (it needs activated usage assets); A2 only keeps the rating tables refreshed. Gate inputs and phase names are defined in `scripts/demo_state.py`; check with `python3 -I scripts/demo_state.py show`. A gate opens only when every one of its phases is `done` or `skipped`, and its evidence is recorded. G2b, G2c and G4 count only when those recipes are selected (unselected phases are `skip`ped).

## Dispatching specialists (Claude Code)
All ledger access is `python3 -I scripts/demo_state.py …` (locked and atomic). Never edit `.demo/state.json` by hand.

1. **Start a wave.** For each agent whose entry gate is open and whose phases are not all done, call the Agent tool with `subagent_type` set to its name. Put the phase list, the wave, the open gates and the spec path (`.demo/demo-spec.json`) in the prompt; `$ORG` and `$API_VERSION` come from settings. Send independent agents in **one message** so they run in parallel (W1: A1, A4, A2. W2: A3, A5).
2. **Entry gates.** W1 needs G0. A3 needs G1 and G2 (G2b if bundles are used) plus the decision "quote term fields deployed". A5 needs G1 plus that decision. A4's storyline (W3) needs G1, G2, G4 (when selected). A4 is dispatched twice: W1 for seed/flows, W3 for the storyline.
3. **Handle `NEEDS:`.** Subagents cannot ask the user. A report ending in `NEEDS: …` means the agent set its phase `blocked` and appended a `requests[]` entry. Read it (`demo_state.py get requests`), ask with AskUserQuestion, record the answer in `decisions[]`, mark the request answered, and re-dispatch that agent.
4. **Serve requests.** Open `pricingSync` or `indexRebuild` requests are served only by A2. Re-dispatch `demo-a2-catalog-pricing` in "serve requests" mode. Others never run those scripts.
5. **Browser lock.** Browser steps use `demo_state.py lock browser acquire|release`. Dispatch at most one browser-using agent at a time.
6. **Tier 1 skills.** Each registry entry lists `skills` (catalogue ids S1-S20). Specialists use them when installed and otherwise follow the recipe steps; the recipes stay the source of truth.
7. **After each wave,** run `demo_state.py show`, confirm the expected gates are open with evidence, and only then start the next wave. A failed gate: read the agent's issues, fix or ask, re-dispatch. Never open a gate for an agent.

The A0 playbook (`a0-playbook.md`) has your own detail for Waves 0 and 4.

## Steps

### Wave 0: Menu, intake and preflight (A0)
1. **Org.** Use `$ORG`. If it is unset, ask which org to use (AskUserQuestion) and tell the user to set it in `.claude/settings.local.json`. Read `instanceUrl` and `username` from the org display.
   - Read the registry's `runNotes` (field reports from earlier runs).
   - Run the **org check** `python3 -I ${CLAUDE_SKILL_DIR}/org_truth.py` (read-only), and copy the result into `spec.orgTruth` at intake: open stages, types, currencies, product families, catalogs, clause categories, template mappers, active procedure versions.
2. **Recipe menu.** Follow `menu.md` exactly. The **"Standard set"** preset (the 17 #Standard recipes) is the recommended default:
   - presence check, then preset, then group tweaks;
   - resolve dependencies, then show the summary and get your confirmation.

   Write the confirmed selection to `spec.modules` and `ledger.selection`.
3. **Intake.**
   - Copy `demo-spec.template.json` to `.demo/demo-spec.json` and fill only the sections of the selected recipes. One AskUserQuestion round, at most 4 questions; everything else defaults from `demo-spec.example.json`.
   - **First question: "Standard (QuantumBit) or custom demo?"** This sets `demo.type`.
     - **standard:**
       - A0 deep-merges **RC-K7 `quantumbit-demo-spec.json`** onto the spec (registry `standardPrefill`). That pre-fills the catalog (verify-and-augment), the RC-30 Guided Quote settings (`guidedSelling.variant = qb-flow`), partners, clauses, the approval digest, SOW scope and the storyline.
       - The proposal is **QB_Customer_Quote as is** (RC-50 Stage 1 from the golden assets; no branding step).
       - QuantumBit services' SOW metadata is set up (RC-52).
       - No catalog or branding questions are asked. The storyline (Coralbay Technologies fresh, Sakura Systems established) is approved, and RC-30 deploys the captured Guided Quote flow as is, so the overlay applies without questions. A0 asks only if the user wants other accounts.
     - **custom:** ask for the customer catalog, and "provide brand assets, or source them from a website (URL)?" (`provided` | `website`). Website-sourced assets are confirmed with the user before use. They drive RC-50 Stage 2 (`proposal.template.stage2`).
   - Fill `intake-mapping.template.md` and read the mapping back to the user before freezing the spec.
   - Other typical asks: prefixes, partners and percentages (RC-22), the approval flow name and rules digest (RC-41), the linked-object business name (RC-35), the Slack workspace state (RC-43), the dashboard running user (RC-80/81).
4. **Collision scan and capability probe.** For each selected recipe, run its own pre-check commands. Also probe the namespace:
```apex
System.debug('PROBE PST=' + (Type.forName('RevSalesTrxn', 'PlaceSalesTransactionExecutor') != null));   // RC-30 in-org pricing; org_truth.py also records it
System.debug('PROBE STDPB=' + [SELECT COUNT() FROM Pricebook2 WHERE IsStandard = true AND IsActive = true]);
System.debug('PROBE ATTRSCHED=' + [SELECT COUNT() FROM PriceAdjustmentSchedule WHERE ScheduleType = 'Attribute' AND IsActive = true]);
```
   - A collision → ask with AskUserQuestion (reuse / rename / abort); never overwrite or delete without confirmation.
   - A missing capability → drop the recipe from the selection and tell the user.
5. **Shared ids → `ledger.ids`:**
   - the standard price book
   - PSMs by name
   - policies
   - adjustment schedules
   - the active pricing procedure
   - rate cards
   - `RLM_SalesTransactionContext`
   - the approval flow name
6. **Ledger.** Run `python3 -I scripts/demo_state.py init --org "$ORG"`, freeze the spec (record its sha256 in the ledger), then `demo_state.py gate G0 --open --by A0 --evidence "..."`. Phases for unselected recipes: `demo_state.py skip <phases>`.

### Waves 1–3: dispatch
Follow "Dispatching specialists". Each agent definition carries its steps; the storyline scenes are in `demo-a4-lifecycle.md`.

### Wave 4: End-to-end, Click Path and hand-off (A0)
1. Re-run every gate check and record any drift.
2. **RC-02 page tidy:** `apply_defaults.py apply --only D-04,D-05` (pages retrieved fresh; reorders and adds, never removes), then `check`.
3. **`A0-click-path`** (when `clickPath.enabled`, default on; hold the browser lock via `demo_state.py lock browser`):
   1. **Capture walk:** in the browser, walk every selected scene in `click-path-scenes.md` on the **capture** accounts (`ZZ Capture <name> <n>`). Record the observed values, waits and failures to `presenter/click-path.capture.json`.
   2. **Presenter folder:** copy the scripts into `.demo/presenter/` . Write `presenter-config.json` with the `$ORG` alias, the checks for the selected recipes, the account sets and the expected starting counts.
   3. **Preflight:** run `python3 -I ${CLAUDE_SKILL_DIR}/preflight.py > preflight.out.txt`. Every FAIL must be fixed, or listed as known in the workbook.
   4. **Workbook:** run `python3 -I ${CLAUDE_SKILL_DIR}/build_click_path.py …` to write `presenter/<Demo name> Click Path.xlsx`. It has Before the call, one tab per selected scene, and If something breaks.
   5. **Deliver** the workbook as a download, and record it in `ledger.clickPath`.
3. Fill `demo-script.md` (the narrative), and link the workbook.
4. Write `cleanup.md`: prefixes, metadata names, `load-result.json`, the storyline ids, and all three account sets.
5. Update the report artifact.
6. `demo_state.py gate DONE --open --by A0 --evidence ...`.

**Account sets (when `clickPath.enabled`).** A4's storyline builds three identical sets of the storyline accounts:

| Set | Name | Use |
|---|---|---|
| Live | spec names | The call; kept clean |
| Rehearsal | `ZZ Rehearsal <name> <n>` | The presenter's dry run; untouched by agents |
| Capture | `ZZ Capture <name> <n>` | A0's capture walk; kept as a finished example |

- **The fresh account** (`accounts[0]`) has an account, a contact and an open opportunity.
- **The established account** (`accounts[1]`) runs its scenes through activated assets (S1–S7). That run is the end-to-end test.
- `<n>` increases on every run, so a dirty set is never reused.

## Verification
- `demo_state.py show`:
  - gates G0–G4 (selected ones) and DONE are open, with evidence;
  - every selected phase is `done`, or `blocked` with an approved fallback;
  - unselected phases are `skipped`.
- No order exists without an activated contract on its quote (`SELECT Id FROM Order WHERE QuoteId IN (...)` vs the contracts' `Status`).
- `SELECT COUNT() FROM AuthProvider WHERE DeveloperName != 'RevCloud' AND CreatedDate = TODAY` returns 0. No new auth providers.
- Storyline contracts: `RenewalTerm2 = 1`, `RenewalTermUnit = 'Annual'`, `Status = 'Activated'`.
- **Order EffectiveDate = Contract StartDate = Quote StartDate** for every storyline order (new business and renewal).
- RC-50: QB_Customer_Quote active with 70 / 68 mapper items (plus `<PFX>_Customer_Quote` after Stage 2).
- `demo-script.md` has a working link for every scene.
- **Click Path** (when enabled):
  - `presenter/<Demo name> Click Path.xlsx` exists, with one tab per selected scene.
  - No `failed` steps remain, other than the ones listed in its If something breaks tab.
  - `preflight.py` prints no FAIL, or only FAILs listed as known on the Before the call tab.
  - The rehearsal accounts still match the live accounts' starting counts.

## More
When a step fails, or for background and version history, read [reference.md](reference.md).
