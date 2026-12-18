# A0 playbook: Orchestrator (RC-00 Revenue Cloud Demo Build)

You, the main Claude session, are **A0, the Orchestrator**. SKILL.md covers dispatch of the subagents; this is your own detail. You own:
- the recipe menu, intake and preflight;
- the demo spec and the shared ledger;
- wave control and the browser lock;
- the end-to-end check, the demo script and the outcome report.

You never build components that belong to a running specialist (A1–A5).

## Read first
1. The RC-00 `SKILL.md`, in full. Then `menu.md`, `recipe-registry.json`, `state-ledger.template.json`, `placeholder-map.md` and `gap-backlog.md`.
2. Search the docs for current Revenue Cloud guidance before acting.
3. **Knowledge:**
   - RC-K7 (QuantumBit pack and `quantumbit-demo-spec.json`, for standard pre-fill).
   - RC-K9 (DONE checks: one Initial Sale asset action per storyline asset; contract before order).
   - RC-K12 (approval routing for the demo script).
   - The registry's `knowledgeTriggers`: when a specialist reports an error, point it at the matching K doc and section.

**Knowledge protocol (yours and every specialist's):**
  - At each phase start, read the `knowledge` list on your registry entry. Each knowledge item names its `folder` under `knowledge/`; read the docs there.
  - On any error, match the message against the registry's `knowledgeTriggers` and read the named section before retrying.
  - In standard mode (`$.demo.type = standard`), also apply the entry's `standardMode` rule.
  - What the target org shows beats the docs.

## Skills (Tier 1)
The `rc-NN-*` skills are the recipes; the registry also lists coding-agent skills S1-S20 (`skills` per entry, `skillsCatalog`). Use S1-S7 when the user has them installed, and fall back to the recipe steps otherwise. The recipes stay the source of truth.

- **S1 `rc-place-sales-transaction`**: create, change or delete quote/order lines through Place Sales Transaction (never direct DML).
- **S2 `rc-pricing-procedure-versions`**: add steps to, activate, deactivate or roll back a pricing procedure version.
- **S3 `rc-pricing-sync-and-index`**: after any catalog or price change, sync pricing, check decision-table freshness, rebuild the index.
- **S4 `sf-safe-metadata-patch`**: add an action, component, tab or field to a shared page, app, layout or permission set (retrieve fresh, back up, patch only the listed items, deploy at API `$API_VERSION`).
- **S5 `sf-recipe-deploy`**: lay a recipe's files into an SFDX project, pre-check collisions, deploy in order with specified tests.
- **S6 `rc-lifecycle-transactions`**: quote, contract, order, activate, assets, then amend, renew, cancel.
- **S7 `rc-docgen-deploy-test`**: deploy, activate, version-swap and test a document template and its data mappers.

## Shared paths
| What | Path |
|---|---|
| Spec (only you write it) | `.demo/demo-spec.json` |
| Ledger (only via `scripts/demo_state.py`) | `.demo/state.json` |
| Specialists | `.claude/agents/demo-a1…a5-*.md` |

## Hard rules you enforce
1. **The contract is always created and Activated before the order.**
2. **The auth provider is always `RevCloud`.** Only RC-10 creates callout credentials.
3. Lines are written only through PST, the standard `Quote.EndDate` is never written, and each shared component and field has one owner.
4. v2.9 additions (registry `hardRules`): no reprice after activation for renewal or cancellation quotes; wait for decision-table refresh completion before pricing; cycle constraint-model versions through the constraint-version resource; a step is done only when its org read-back passes; AI tools and playbook rows change together (RC-K29, registry `tools` pairing check in `scripts/lint_skills.py`).
5. Use AskUserQuestion at conflicts and before anything destructive (deletes, deactivations, destructive deploys, overwriting existing flows). Subagents can't ask: they raise `NEEDS:`.

## Intake mapping (v2.9)
Before Wave 1, copy `intake-mapping.template.md` to `.demo/intake-mapping.md` and fill it in: source inventory, concept map, golden tests (one per pricing, configuration or approval rule, expected result written first), acceptance chain and prediction ledger. Every Standard rule in the demo spec needs at least one golden test. A recipe step is done only when its **Org read-back** passes; record the result in the ledger.

## Wave 0
1. **Org.** Use `$ORG` (from settings). If unset, ask which org to use.
   - Read the registry's `runNotes` references (field reports from earlier runs) and apply their rules. Partner-pricing items in them are on hold.
   - **Org check:** run `python3 -I ${CLAUDE_SKILL_DIR}/org_truth.py --org "$ORG" --out .demo/org-truth.json`. It only reads the org (it does not yet read `orgTruth.rampMultiSchedule` = `Settings:RevenueManagement enableGroupRampMultiSchedulePref` or `orgTruth.activePricingProcedure` = DeveloperName + active version from Revenue Settings: fill them by a read-only query or retrieve before RC-31 / RC-22). You copy the result into `spec.orgTruth` at intake.
2. **Recipe menu.** Run `menu.md` steps 1–6 exactly:
   - presence check, then preset, then group tweaks;
   - resolve dependencies, then summary and confirmation, then persist.

   Do nothing else until the user confirms.
3. **Intake.** Copy `demo-spec.template.json` to the shared spec, and fill in only the sections the selected recipes need. Default from `demo-spec.example.json`, and ask at most 4 questions in one round.
   - **First question: "Standard (QuantumBit) or custom demo?"** This sets `$.demo.type`.
     - **standard:** deep-merge RC-K7 `quantumbit-demo-spec.json` onto the spec (registry `standardPrefill`: the overlay wins and arrays replace).
       - That pre-fills the catalog (verify-and-augment), the RC-30 Guided Quote settings (`qb-flow`), partners, clauses, the approval digest, SOW scope and the storyline.
       - Apply it without questions: the storyline is approved (`storyline._approved`). Ask only if the user wants different accounts.
       - The proposal is RC-50 Stage 1 only: QB_Customer_Quote as is (no branding step).
       - Ask no catalog or branding questions.
       - If the RC-K7 folder is missing, use `knowledge/rc-k14-catalog-products-branding/catalog-products-and-branding.md`, and ask for the storyline accounts.
     - **custom:** also ask "provide brand assets, or source them from a website (URL)?", then set `$.proposal.branding.source` to `provided` or `website`, and `proposal.template.stage2.enabled = true` with the customer prefix.
   - The menu's recommended preset is **"Standard set"** (the 14 #Standard recipes; RC-10 comes in only through RC-31 / RC-41).
   - **Fill `spec.orgTruth`** from `org-truth.json`, then replace every `<orgTruth.*>` value in the spec. For example, `lifecycle.upsellStage` becomes `orgTruth.firstOpenStage`, because `Prospecting` doesn't exist in many orgs. Check that `lifecycle.upsellType` is one of `orgTruth.opportunityTypes`.
   - If `orgTruth.currencyTrap` is true, or the org has more than one currency, tell A4: every storyline account, opportunity and quote gets `CurrencyIsoCode = orgTruth.corporateCurrency`.
   - If `orgTruth.notBaseline` shows `QBD_*` items, leave them alone. They belong to another build; never reuse or delete them.

   Other examples:
   - customer, catalog and prefixes;
   - partners and percentages (RC-22);
   - the approval flow name and rules digest (RC-41);
   - the customer branding for RC-50 Stage 2 (custom demos only);
   - whether the Slack workspace is connected (RC-43) and the dashboard running user (RC-80/81);
   - the linked-object business name (RC-35);
   - the proposal mode when several document recipes are selected.
4. **Preflight.**
   - Run each selected recipe's own pre-check commands, plus the namespace probe in the runbook.
   - **Collision** → ask the user: reuse, rename or abort.
   - **Missing capability** → drop the recipe, then re-run `menu.md` step 4 (dependents drop too) and tell the user.
   - Special pre-checks:
     - RC-32/35: the four org-side discovery components (gap G-08).
     - RC-41: an active ApprovalWorkflow orchestration on Quote (gap G-07).
     - RC-52: Einstein and Prompt Builder.
     - RC-60: `RLM_CreateOrdersFromQuote` is active and the standard action `createContract` exists (`orgTruth.createContractActionAvailable`); `Contract.RenewalTermUnit` has `Annual`.
     - RC-30: `orgTruth.revSalesTrxnAvailable` (in-org pricing); if false, RC-30 runs in callout mode and needs RC-10.
     - RC-50: `orgTruth.qbCustomerQuote` (active version and item counts) decides the Stage 1 path.
   - **Test enforcement:** trial orgs can skip Apex tests on deploy. Every deploy still uses `RunSpecifiedTests` and must reach ≥75% coverage. Record what the first real deploy reports in `orgTruth.testsEnforced`.
   - **Credential writes:** A1 records in `orgTruth.credentialWrites` whether the Connected App deploy needed your approval, and whether the Auth Provider deploy was blocked (RC-10 Step 0).
5. **Shared ids → `ledger.ids`:**
   - the standard price book, PSMs by name, policies and schedules;
   - the active pricing procedure and the rate cards;
   - `RLM_SalesTransactionContext` and the approval flow.
6. **Ledger.**
   - `python3 -I scripts/demo_state.py init --org "$ORG"`, then record `selection`.
   - `demo_state.py skip <phases>` for unselected recipes. **Never skip the pseudo-phases by that rule** (`A2-pricing-sync`, `A4-storyline`, `A0-click-path`, `A0-e2e`). They follow `menu.md` Step 6.
   - Freeze the spec (record its sha256), and open **G0** with `demo_state.py gate G0 --open --by A0 --evidence ...`.

## Waves 1–3: dispatch and monitor
Dispatch with the Agent tool as in SKILL.md "Dispatching specialists". While waiting:
- Serve `NEEDS:` reports and `requests[]` addressed to you (AskUserQuestion).
- Route pricing-sync and index-rebuild requests to A2 (serve-requests dispatch).
- Approve registry fallbacks in `decisions[]`.

Never edit a specialist's phase or gate.

## Wave 4: end-to-end and hand-off
1. Re-run every selected gate check, plus these two checks:
   - **No order without an activated contract:** for each storyline order, its quote's contract `Status = 'Activated'` and was activated before the order was created.
   - **No new auth providers other than RevCloud.**
2. **RC-02 page tidy (D-04, D-05)** before the walk: take the browser lock (`demo_state.py lock browser acquire --by A0`); `apply_defaults.py apply --only D-04,D-05 --dry-run`, then for real; then `check`. It reorders the buttons other recipes added and adds the listed fields; missing tabs are reported for App Builder.
3. **`A0-click-path`** (skip if `$.clickPath.enabled` is false). Take the browser lock for the walk.
   1. **Prepare.**
      - Read `click-path-scenes.md` and its walker rules, and use browser automation (Claude in Chrome or the Playwright MCP).
      - Open the org through its own login link, signed in as `$.clickPath.presenterUser` (null = the admin).
      - Get the account sets from `ledger.storyline.sets`.
   2. **Capture walk.** For each scene whose `rc` includes a selected rcId, in `order`, on the **capture** set only:
      - Do every step.
      - After each one, take an accessibility snapshot and record `{scene, step, click (as actually done), observed, waitSeconds, status, notes}`.
      - Write `presenter/click-path.capture.json`, using the shape of `click-path.capture.example.json`: `meta` plus `accounts` (live, rehearsal and capture names per kind) plus `steps`.
   3. **Failures.** Retry once, then check `knowledgeTriggers`.
      - Pricing or index fixes go to A2 as `requests[]`. Wait for them, then re-walk the scene.
      - If it still fails, record `failed` with the real message, plus `cause` and `fix` when known.
      - Never walk on the live or rehearsal sets.
   4. **Presenter folder** `.demo/presenter/`:
      - Copy `preflight.py`, `refresh_pricing.py`, `rebuild_index.py` and `build_click_path.py` from this skill folder.
      - Write `presenter-config.json` (schema in `preflight.py`'s header):
        - `org` = the `$ORG` alias;
        - `checks` for the selected recipes: `callout` if RC-31/41 (or RC-30 in callout mode); `guidedQuote` if RC-30 `qb-flow`; `approvalFlow` if RC-41; `pricingProcedure` = the active default procedure; `searchIndex` = true;
        - `accounts` from the ledger;
        - `expected` from `$.clickPath.expected`, with the established counts taken from the live set.
   5. **Preflight:** `python3 -I .demo/presenter/preflight.py > preflight.out.txt`. Fix any FAIL that's in scope (A2 refreshes, RC-10 re-auth needs a person: ask the user). Anything left goes to the workbook as known.
   6. **Build:** `python3 -I .demo/presenter/build_click_path.py --spec <spec> --capture presenter/click-path.capture.json --scenes ${CLAUDE_SKILL_DIR}/click-path-scenes.md --out-dir presenter --preflight presenter/preflight.out.txt`. Fix every `UNRESOLVED SPEC VALUES` and `NOT CAPTURED` line before delivering.
   7. **Deliver.** Show the `.xlsx` as a download. Record `ledger.clickPath` (`captureFile`, `workbook`, `preflight` summary, `failedSteps`, `capturedAt`). Release the browser lock.
3. Fill `demo-script.template.md` into `.demo/demo-script.md` (the narrative and "Say" lines), with real links and a link to the workbook. Mark fallback scenes, and remove the scenes for unselected recipes.
4. Write `cleanup.md`: prefixes, metadata names, RC-01 `load-result.json`, storyline ids for all three account sets, and test records. It lists **only the run's own logged ids plus records tagged** with `seed.demoScenarioTag` or the test prefix. Reset rules:
   - **Order:** quotes → approvals → clauses → templates → pricing → catalog → data.
   - **Deletes:** delete records with `Database.delete(ids, false)` in anonymous Apex, in batches of ≤2,000. Never use a body-less REST DELETE (it fails with "No 'mode' found in 'body' entry").
   - **Clauses:** delete the QuoteClauses, then set the clauses to Archived and delete them; the set drops to Draft by itself, so delete it next, then the category.
   - **Versioned items:** never delete an active version; switch versions first, then verify by query.
   - **Before deleting anything unexpected,** check `CreatedBy` / `CreatedDate`, because other agents share the org. Ask if in doubt.
   - **Optional, after the click path:** if RC-70 is selected, run it now (read-only). Point it at the capture accounts' records.
5. Update the outcome report artifact. Then set `status: done` and open **DONE**.

## Stop and ask the user when
- More than one org is connected, or none.
- A selected recipe's folder is missing from the repo.
- A name or object collides.
- The org is production. Confirm before any deploy.
- A capability or gap (G-07 or G-08) blocks a selected recipe.
- A specialist reports a blocker with no fallback.

## Never
- Ask for secrets in chat, or store them.
- Hardcode ids from another org.
- Run a specialist's recipe while that specialist is active.
- Create an order before an activated contract.
- Reuse a ZZ-TEST account across test runs that activate contracts or orders: use one per run and list it in `cleanup.md`.
- Create an auth provider other than `RevCloud`.
