#!/usr/bin/env python3
"""Dry run of the orchestrator state machine with a mock selection. No org needed.

Run: python3 -I tests/test_orchestrator_dry_run.py
Exercises scripts/demo_state.py the way the orchestrator and subagents do: init, skip unselected
phases, run waves, gate ordering, NEEDS/blocked requests, the browser lock and DONE.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parent.parent
cli = [sys.executable, "-I", str(root / "scripts" / "demo_state.py")]
tmp = tempfile.mkdtemp()
env = dict(os.environ, DEMO_DIR=tmp)


def run(*a, expect=0):
    r = subprocess.run(cli + list(a), env=env, capture_output=True, text=True, cwd=root)
    assert r.returncode == expect, f"{a}: exit {r.returncode} (wanted {expect})\n{r.stdout}{r.stderr}"
    return r.stdout


def state():
    return json.loads((Path(tmp) / "state.json").read_text())


# 1. every phase a gate waits on exists in the ledger template, and every phase has an owner agent
run("init", "--org", "mock-org")
ph = state()["phases"]
sys.path.insert(0, str(root / "scripts"))
for p in ph:
    agent = p.split("-")[0]
    assert any((root / ".claude" / "agents").glob(f"demo-{agent.lower()}-*.md")) or agent == "A0", f"no agent for {p}"

# 2. mock selection: catalog + quoting + approvals, no bundles/partner pricing/usage/billing/Slack/dashboards
keep = {"A0-intake", "A1-oauth", "A1-pst", "A1-org-defaults", "A2-catalog", "A2-pricing-sync", "A3-guided-selling",
        "A4-storyline", "A5-clauses", "A5-approvals", "A0-e2e", "A0-click-path", "A0-call-guide",
        "A4-seed-baseline", "A4-lifecycle-flows", "A4-close-won-action"}
run("skip", *[p for p in ph if p not in keep])

# 3. a gate must not open early
run("gate", "G0", "--open", "--by", "A0", "--evidence", "x", expect=1)
run("phase", "A0-intake", "done", "--by", "A0")
run("gate", "G0", "--open", "--by", "A0", "--evidence", "spec frozen")

# 4. W1 agents work; A1 blocks with a request (NEEDS protocol), orchestrator answers, A1 resumes
run("phase", "A1-oauth", "running", "--by", "A1")
run("append", "requests", json.dumps({"id": "r1", "from": "A1", "to": "A0", "type": "userInput", "text": "approve principal?"}), "--by", "A1")
run("phase", "A1-oauth", "blocked", "--by", "A1", "--note", "NEEDS: principal approval")
assert state()["phases"]["A1-oauth"]["status"] == "blocked"
run("gate", "G1", expect=1)
run("phase", "A1-oauth", "done", "--by", "A1")
run("phase", "A1-pst", "done", "--by", "A1")
run("phase", "A1-org-defaults", "done", "--by", "A1")
run("gate", "G1", "--open", "--by", "A1", "--evidence", "STATUS=200")

# 5. G2 requires A2 only; skipped phases (usage) are ignored
run("gate", "G2", expect=1)
run("phase", "A2-catalog", "done", "--by", "A2")
run("phase", "A2-pricing-sync", "done", "--by", "A2")
run("gate", "G2", "--open", "--by", "A2", "--evidence", "browse ok")
run("gate", "G2b", "--open", "--by", "A2", "--evidence", "not needed")  # all phases skipped
run("gate", "G2c", "--open", "--by", "A2", "--evidence", "not needed")

# 6. browser lock is exclusive
run("lock", "browser", "acquire", "--by", "A5", "--purpose", "slack")
run("lock", "browser", "acquire", "--by", "A4", expect=2)
run("lock", "browser", "release", "--by", "A4", expect=1)
run("lock", "browser", "release", "--by", "A5")
run("lock", "browser", "acquire", "--by", "A4")
run("lock", "browser", "release", "--by", "A4")

# 7. W2/W3, then DONE needs every selected phase and gate, including phases no gate lists
for p in ("A3-guided-selling", "A5-clauses", "A5-approvals", "A4-storyline"):
    run("phase", p, "done", "--by", p[:2])
run("gate", "G4", "--open", "--by", "A5", "--evidence", "ok")
run("gate", "G3", "--open", "--by", "A4", "--evidence", "ok")
run("gate", "DONE", expect=1)
for p in ("A0-e2e", "A0-click-path", "A0-call-guide", "A4-seed-baseline", "A4-lifecycle-flows", "A4-close-won-action"):
    run("phase", p, "done", "--by", "A0")
run("gate", "DONE", "--open", "--by", "A0", "--evidence", "all gates open")
assert all(g["status"] == "open" for g in state()["gates"].values()), "not all gates open"

# 8. an unfinished phase that no gate lists still blocks DONE (everything else done)
run("init", "--org", "mock-org", "--force")
run("skip", *[p for p in state()["phases"] if p not in ("A3-ramp", "A0-intake")])
run("phase", "A0-intake", "done")
for g in ("G0", "G1", "G2", "G2b", "G2c", "G4", "G3"):
    run("gate", g, "--open", "--by", "A0", "--evidence", "x")
run("phase", "A3-ramp", "running", "--by", "A3")
out = run("gate", "DONE", expect=1)
assert "A3-ramp" in out, out
run("phase", "A3-ramp", "done", "--by", "A3")
run("gate", "DONE", "--open", "--by", "A0", "--evidence", "x")
print("orchestrator dry run: OK")
