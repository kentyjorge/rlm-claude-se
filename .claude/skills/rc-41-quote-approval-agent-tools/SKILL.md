---
name: rc-41-quote-approval-agent-tools
description: "Use when AI agents (Slackbot MCP, Agentforce, Claude) need invocable Apex tools to preview, explain and submit quote approvals. Requires flow-based approvals."
---

> **#Standard** · Used in almost every Revenue Cloud demo org. Part of the RC-00 "Standard set" preset.

# Quote Approval Tools for AI Agents (Preview, Explain, Submit)

## Overview
Gives any AI agent (Slackbot through an MCP server, Agentforce, Claude, or any client that can call Salesforce invocable actions) safe, reliable tools for quote approvals in a Revenue Cloud org that uses flow-based **approval orchestration**:

| Tool (invocable Apex) | What it does | Side effects |
|---|---|---|
| **Preview Quote Approvals** (`PreviewQuoteApprovalsAction`) | Lists the approval steps the active approval process would trigger for a quote, and who approves each one | None (simulated) |
| **Get Quote Approval Context** (`GetQuoteApprovalContextAction`, generic explain) | Preview steps + the quote's approval-relevant field values + its lines by discount + guidance. The agent explains the why and what would avoid it. | None |
| **Explain Quote Approvals** (`ExplainQuoteApprovalsAction`, optional, org-specific) | Explains approvals using the org's approval *data subflow*, with a what-if for proposed discounts or payment terms that is rolled back | None (savepoint rollback) |
| **Submit Quote For Approval** (`SubmitQuoteForApprovalAction`) | Starts the approval orchestration; idempotent | Creates the approval submission |

All four share `QuoteApprovalService`. It calls the Advanced Approvals **Preview Approval API** through a loopback Named Credential, falls back to the in-flight submission's work items, resolves User, Group and Queue names, and starts the orchestration with `Flow.Interview`.

**Recommended explain pattern:** use **Get Quote Approval Context**. It reads whatever the approval process returns, so it keeps working when steps, groups or conditions change; the admin only maintains a short rules digest in the agent's instructions. `ExplainQuoteApprovalsAction` depends on specific output variables of one org's data subflow (see `approval-flow-contract.json`), so treat it as optional.

Worked example: customer demo org (Nov 2026), orchestration `RLM_Quote_Smart_Approval` v8 (Discount, Finance and Legal chains), Slackbot through the `Quantum20rcaquoting` MCP server.

## Prerequisites

### Required Connections
- **Salesforce org** (target org `$ORG`) with System Administrator access: Revenue Cloud quoting, plus flow-based approvals (an active **ApprovalWorkflow** orchestration on Quote). Alias: `$ORG`.

### Other Requirements
- **Approval orchestration on Quote**, active, with input variables `recordId`, `submitter`, `submissionComments` (String). Note its API name: `{{APPROVAL_FLOW}}`.
- **Optional:** the approval data subflow (`{{APPROVAL_DATA_FLOW}}`), only if you deploy `ExplainQuoteApprovalsAction`.
- **API version:** 66.0 or later for the classes; the Preview Approval API path uses `v67.0`.
- **RevCloud self-org callout stack (required):** run the **RevCloud Self-Org OAuth Setup** recipe first. It creates Connected App `RevCloud`, Auth Provider `RevCloud`, External Credential `SelfOrgOAuthEC`, Named Credential `SelfOrgNC` and permission set `SelfOrg_OAuth_Callout_Access`, and its test callout must print `STATUS=200`. The auth provider is **always `RevCloud`**. This recipe ships no credential metadata of its own, so never create a second auth provider.
- **MCP server (Slackbot / MCP clients):** a Salesforce-hosted MCP server (Setup → API Catalog → MCP Servers) the agent is connected to.
- **Tooling:** use the `sf-deploy` / `sf-metadata` skills (sf-skills plugin) for deploy patterns, and `browser automation (Claude in Chrome or the Playwright MCP)` only if the RevCloud principal needs re-authenticating.

Supporting files:

| File | Purpose |
|---|---|
| `QuoteApprovalService.cls` + test | Shared service (preview via API, live fallback, name resolution, idempotent submit) |
| `PreviewQuoteApprovalsAction.cls` | Preview tool |
| `GetQuoteApprovalContextAction.cls` + test | Generic explain tool (new, compiled against the source org; see Notes) |
| `ExplainQuoteApprovalsAction.cls` + test | Optional org-specific explain and what-if |
| `SubmitQuoteForApprovalAction.cls` | Submit tool |
| `approval-flow-contract.json` | Flow variables the tools rely on, and the Preview API request and response shape |
| `mcp-approval-tools.xml` | MCP server tool entries with current descriptions |
| `agent-instructions.md` | Drop-in approvals section for the agent's playbook |
| `explain-example.md` | Generic explain example: rules digest, call, real response, agent answer |

## Preflight (read-only on the org)
```bash
bash "${CLAUDE_SKILL_DIR}/../../../scripts/check-org.sh"
```
Check every item under Prerequisites against the org before building. On a conflict, ask the user (AskUserQuestion).

## Build

### Step 0: Discover the approval process
```bash
sf data query --target-org "$ORG" --use-tooling-api -q "SELECT Definition.DeveloperName, VersionNumber, Status, ProcessType FROM Flow WHERE ProcessType = 'ApprovalWorkflow' AND Status = 'Active'"
```
Retrieve the active orchestration and confirm its input variables, `recordId`, `submitter` and `submissionComments`:
```bash
sf project retrieve start --metadata "Flow:{{APPROVAL_FLOW}}" --target-org "$ORG" --target-metadata-dir tmp/flows --unzip
grep -A6 "<variables>" tmp/flows/unpackaged/unpackaged/flows/{{APPROVAL_FLOW}}.flow | grep -E "<name>|<isInput>"
```
- If the names differ, stop and adjust the `inputs` map in `QuoteApprovalService.submitForApproval`.
- Check for existing classes with the same names: `SELECT Name FROM ApexClass WHERE Name IN ('QuoteApprovalService','PreviewQuoteApprovalsAction','GetQuoteApprovalContextAction','ExplainQuoteApprovalsAction','SubmitQuoteForApprovalAction')`. If they exist, compare them before overwriting, and back them up; confirm with the user (AskUserQuestion) before overwriting any existing class.

### Step 1: Use the RevCloud loopback callout (no new credentials)
The Preview Approval API is a REST endpoint on the same org, so Apex calls it through the Named Credential `SelfOrgNC`. That credential belongs to the **RevCloud Self-Org OAuth Setup** recipe; this recipe only checks it and grants access.
1. **Check the stack exists and points to RevCloud:**
```bash
sf data query --target-org "$ORG" -q "SELECT DeveloperName FROM NamedCredential WHERE DeveloperName = 'SelfOrgNC'"
sf project retrieve start --metadata "ExternalCredential:SelfOrgOAuthEC" --target-org "$ORG" --target-metadata-dir tmp/ec --unzip
grep -n "<authProvider>" tmp/ec/unpackaged/unpackaged/externalCredentials/SelfOrgOAuthEC.externalCredential   # expect RevCloud
```
   - If `SelfOrgNC` is missing, or `SelfOrgOAuthEC` points anywhere other than `RevCloud`, stop. Run (or repair) the RevCloud Self-Org OAuth Setup recipe first.
2. **Confirm the callout works:** run that recipe's `test-callout.apex`. Expect `STATUS=200`. A 401 means the principal isn't authenticated; re-authenticate it (OAuth recipe step 8).
3. **Grant access:** assign `SelfOrg_OAuth_Callout_Access` to every user who runs the tools (reps, approvers, and the MCP integration user):
```bash
sf org assign permset --name SelfOrg_OAuth_Callout_Access --target-org "$ORG" --on-behalf-of {{USERNAME_1}} --on-behalf-of {{MCP_INTEGRATION_USERNAME}}
```

### Step 2: Point the code at the org's flows
Edit the constants only:
- `QuoteApprovalService.FLOW_API_NAME` = `{{APPROVAL_FLOW}}`
- `QuoteApprovalService.NAMED_CREDENTIAL` = `callout:SelfOrgNC`
- `QuoteApprovalService.PREVIEW_PATH`: keep `/services/data/v$API_VERSION/connect/advanced-approvals/approval-submission/preview`, or use a later version
- `ExplainQuoteApprovalsAction.DATA_FLOW` = `{{APPROVAL_DATA_FLOW}}` (optional class)
- `GetQuoteApprovalContextAction.DEFAULT_HEADER_FIELDS`: the Quote fields that drive approvals in this org (payment terms, clause checkboxes, term). Unknown fields are skipped at runtime.

### Step 3: Deploy the classes with tests
Put the class files in `force-app/main/default/classes/`. Deploy the core set, and add the optional Explain pair only if the data subflow matches `approval-flow-contract.json`:
```bash
sf project deploy start --source-dir force-app/main/default/classes --target-org "$ORG" --test-level RunSpecifiedTests --tests QuoteApprovalServiceTest --tests GetQuoteApprovalContextActionTest --tests ExplainQuoteApprovalsActionTest --wait 30
```
- Production orgs need 75% coverage or more.
- The tests mock the Preview API (`QuoteApprovalService.calloutMock`).
- Orchestration launch is skipped inside tests (`Test.isRunningTest()`), because orchestration steps can't run in Apex tests.

### Step 4: Expose the tools to the agent
- **MCP server (Slackbot, Claude, other MCP clients):** add the entries from `mcp-approval-tools.xml` to the server: Setup → API Catalog → MCP Servers → (server) → Tools, or deploy the `McpServerDefinition`. Keep the description overrides; agents choose tools and fill inputs from them. Also add the orchestration flow itself (`fa:flow-{{APPROVAL_FLOW}}`) if you want the agent able to launch it directly.
- **Agentforce:** add each class as an Apex action (`apex://PreviewQuoteApprovalsAction`, etc.) to the quoting topic, using the same descriptions.
- **Other clients:** call `POST /services/data/v$API_VERSION/actions/custom/apex/GetQuoteApprovalContextAction` with `{"inputs":[{"quoteId":"0Q0..."}]}`.

### Step 5: Add the agent instructions
Paste `agent-instructions.md` into the agent's playbook or instructions, and write the org's **rules digest**: one short paragraph per approval chain. Use `explain-example.md` as the model. When the approval process changes, update the digest; the tools need no change.

### Step 3b (optional): Variant B, fixed-threshold Explain
Use Variant B when the org's approval rules are simple discount bands plus a payment-terms check, and the data subflow **doesn't** return the `approval-flow-contract.json` variables. The source demo org on Dec 17, 2026 was such an org: under 15% none, 15%+ Manager, 25%+ Director (after Manager), 35%+ VP (after Director), and a Payment Terms step (Manager group) whenever terms are not exactly Net 30.
1. Read the org's thresholds and steps first:
   - the pricing approval-level element that stamps `RLM_Approval_Level_Calc__c` on lines;
   - the orchestration's step entry conditions.
   See RC-K12, "Deriving the threshold table".
2. Copy `variant-b-ExplainQuoteApprovalsAction.cls` and `variant-b-ExplainQuoteApprovalsActionTest.cls` to `ExplainQuoteApprovalsAction.cls` and `ExplainQuoteApprovalsActionTest.cls`, **replacing** the default pair, with the usual meta files.
3. Set `MANAGER_AT`, `DIRECTOR_AT`, `VP_AT`, `STANDARD_TERMS` and `DATA_FLOW` to the org's values. Then update the level labels in the test.
4. Deploy with `--tests ExplainQuoteApprovalsActionTest`. In the source org: 7/7 passed, 98% coverage.

What Variant B returns:
- who approves (Preview Approval API);
- the level from the data subflow;
- per-line bands, headroom per line, and a path to `targetLevel` (0 = no approval) with the approximate revenue impact;
- an in-memory what-if for `proposedDiscountsJson` / `proposedPaymentTerms`.

It performs **no DML**, unlike the default class, which uses a rolled-back savepoint. It warns when the stored level and the line discounts disagree (the quote needs a reprice). **Never copy it between customers unchanged.**

## Verify
1. **Callout works:** run Preview on any quote. Expect `success = true` and `source = "preview"`. Make sure there's no "Preview API unavailable" text in the summary.
   ```apex
   PreviewQuoteApprovalsAction.Request p = new PreviewQuoteApprovalsAction.Request(); p.quoteId = '{{TEST_QUOTE_ID}}';
   System.debug(PreviewQuoteApprovalsAction.previewApprovals(new List<PreviewQuoteApprovalsAction.Request>{ p })[0].summary);
   ```
2. **No approval case:** a quote under every threshold returns `approverCount = 0`.
3. **Approval case:** a quote that crosses a threshold (e.g. a line at 20%, or a clause checkbox checked) returns the expected steps and approver names. Source org: quote 00000292 returned *Discount – Ann Wu* and *Legal – Legal group*.
4. **Context:** Get Quote Approval Context on the same quote returns the approvals, the facts (payment terms, checkboxes) and the lines sorted by discount, and saves nothing.
5. **Submit:** on a test quote, Submit returns `Pending`. Check `SELECT Status FROM ApprovalSubmission WHERE RelatedRecordId = '{{TEST_QUOTE_ID}}'` and the `ApprovalWorkItem` records. Submitting again returns `AlreadyPending`, with no second submission.
6. **From the agent:** ask "does quote 00000292 need approval and why?". The answer names each approver and the value that triggered it, and offers to submit without submitting.

## Undo (draft, untested: run on a scratch org before relying on it)
Confirm with the user (AskUserQuestion) first. Nothing here creates credentials or data, so undo is metadata only.
1. **Agent side:** remove the tool entries added from `mcp-approval-tools.xml` (Setup → API Catalog → MCP Servers → Tools, or redeploy the `McpServerDefinition` without them), remove the Apex actions from the Agentforce quoting topic, and remove the approvals section pasted from `agent-instructions.md`.
2. **Revoke access** if you assigned it only for this build: `sf org unassign permset --name SelfOrg_OAuth_Callout_Access --on-behalf-of {{USERNAME_1}} -o "$ORG"`. Skip it if other builds use the permission set.
3. **Delete the classes** (actions first, then the service and tests): `sf project delete source -m "ApexClass:PreviewQuoteApprovalsAction" -m "ApexClass:GetQuoteApprovalContextAction" -m "ApexClass:ExplainQuoteApprovalsAction" -m "ApexClass:SubmitQuoteForApprovalAction" -m "ApexClass:QuoteApprovalServiceTest" -m "ApexClass:GetQuoteApprovalContextActionTest" -m "ApexClass:ExplainQuoteApprovalsActionTest" -m "ApexClass:QuoteApprovalService" -o "$ORG"` (drop the Explain entries if not deployed). If Step 0 backed up earlier versions, redeploy them instead.
4. **Leave** the RevCloud stack (`RevCloud`, `SelfOrgOAuthEC`, `SelfOrgNC`); it is owned by the RevCloud Self-Org OAuth Setup recipe and shared with other builds.
5. Cannot be undone: any `ApprovalSubmission` created by Verify step 5 stays; recall it from the quote or the approval tools.

## Troubleshooting and background
When a step fails, or for background and version history, read [reference.md](reference.md).
