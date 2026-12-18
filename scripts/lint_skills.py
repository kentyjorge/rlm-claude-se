#!/usr/bin/env python3
"""Lint skills, agents, commands, links, JSON and Python. Exit 1 on any ERROR.

Run: python3 -I scripts/lint_skills.py
"""
import json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
skills = root / ".claude" / "skills"
errors, warns = [], []
err = lambda m: errors.append(m)
warn = lambda m: warns.append(m)
rel = lambda p: str(p.relative_to(root))


def frontmatter(p):
    t = p.read_text()
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    if not m:
        return None
    fm = {}
    for line in m.group(1).split("\n"):
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip()
    return fm


def unquote(v):
    return v[1:-1] if len(v) > 1 and v[0] == v[-1] == '"' else v


# --- skills
REQUIRED = ["Prerequisites", "Preflight", "Build", "Verify", "Undo"]
for d in sorted(p for p in skills.iterdir() if p.is_dir()):
    sm = d / "SKILL.md"
    if not sm.exists():
        err(f"{rel(d)}: no SKILL.md")
        continue
    fm = frontmatter(sm)
    if fm is None:
        err(f"{rel(sm)}: no frontmatter")
        continue
    if fm.get("name") != d.name:
        err(f"{rel(sm)}: name '{fm.get('name')}' != dir '{d.name}'")
    desc = fm.get("description", "")
    if not (len(desc) > 1 and desc[0] == desc[-1] == '"'):
        err(f"{rel(sm)}: description must be double-quoted")
    desc = unquote(desc)
    if not re.match(r"Use (when|to|for)\b", desc):
        warn(f"{rel(sm)}: description should start 'Use when…'")
    if not (30 <= len(desc) <= 1024):
        err(f"{rel(sm)}: description length {len(desc)} outside 30-1024")
    body = sm.read_text()
    if d.name.startswith("rc-") and not d.name.startswith(("rc-00", "rc-70")):
        for h in REQUIRED:
            if not re.search(rf"^#+ .*{h}", body, re.M | re.I):
                err(f"{rel(sm)}: missing '{h}' heading")
        if "check-org.sh" not in body:
            err(f"{rel(sm)}: Preflight does not call check-org.sh")
    if len(body.split("\n")) > 500:
        warn(f"{rel(sm)}: {len(body.splitlines())} lines; move detail to reference.md")

# --- agents and commands
for kind, need in (("agents", ["name", "description", "model"]), ("commands", ["description"])):
    for f in sorted((root / ".claude" / kind).glob("*.md")):
        fm = frontmatter(f)
        if fm is None:
            err(f"{rel(f)}: no frontmatter")
            continue
        for k in need:
            if not fm.get(k):
                err(f"{rel(f)}: frontmatter missing '{k}'")
        if kind == "agents" and fm.get("name") != f.stem:
            err(f"{rel(f)}: name != filename")

# --- links and skill-dir references
link = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
mds = list(skills.rglob("*.md")) + list((root / "knowledge").rglob("*.md")) + [root / "CLAUDE.md"]
for f in mds:
    text = f.read_text()
    for m in link.finditer(text):
        t = m.group(1)
        if t.startswith(("http", "mailto", "/", "<")) or "$" in t or "private/" in t:
            continue
        if not (f.parent / t).resolve().exists():
            err(f"{rel(f)}: dead link {t}")
    sk = next((p for p in f.parents if p.parent == skills), None)
    if sk:
        for m in re.finditer(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
            t = m.group(1).rstrip(".")
            if not (sk / t).resolve().exists():
                err(f"{rel(f)}: ${{CLAUDE_SKILL_DIR}}/{t} not found")

# --- registry
reg = json.loads((skills / "rc-00-demo-orchestrator" / "recipe-registry.json").read_text())
for e in reg["entries"]:
    if e.get("folder") and not (root / e["folder"]).is_dir():
        err(f"registry {e['rcId']}: folder {e['folder']} missing")
    for k in e.get("knowledge") or []:
        kf = k.get("folder") if isinstance(k, dict) else None
        if kf and not (root / "knowledge" / kf).exists() and not (root / kf).exists():
            warn(f"registry {e['rcId']}: knowledge folder {kf} missing")

# --- registry tools pairing (RC-K29): each rca_* tool has a playbook row, one owning recipe
owners = {}
for e in reg["entries"]:
    for t in e.get("tools") or []:
        n = t["name"]
        if n in owners:
            err(f"registry tool {n}: owned by both {owners[n]} and {e['rcId']}")
        owners[n] = e["rcId"]
        rows = t.get("playbookRows") or []
        if not rows:
            err(f"registry tool {n} ({e['rcId']}): no playbookRows")
        for row in rows:
            rp = root / row
            if not rp.is_file():
                err(f"registry tool {n}: playbook file {row} missing")
            elif n not in rp.read_text():
                err(f"registry tool {n}: no row mentioning it in {row}")
        cls = t.get("class", "").split()[0]
        cr = t.get("classRecipe")
        cfolder = next((x["folder"] for x in reg["entries"] if x["rcId"] == cr), None) if cr else e["folder"]
        if cr and not cfolder:
            err(f"registry tool {n}: classRecipe {cr} not in registry")
        elif cls and not list((root / cfolder).rglob(cls + ".cls")):
            err(f"registry tool {n}: class {cls}.cls not found under {cfolder}")
        for v in t.get("variants") or []:
            if not list((root / e["folder"]).rglob(v)):
                err(f"registry tool {n}: variant file {v} not found under {e['folder']}")
planned = {n for e in reg["entries"] for n in (e.get("plannedTools") or [])}
for n in planned & set(owners):
    err(f"registry tool {n}: both planned and owned")
for pb in (skills).rglob("playbook-*.md"):
    for m in sorted(set(re.findall(r"\brca_\w+", pb.read_text()))):
        if m not in owners and m not in planned:
            warn(f"{rel(pb)}: tool {m} has no owning recipe in registry tools")

# --- JSON, Python, stray .txt
for f in root.rglob("*"):
    if ".git" in f.parts or "private" in f.parts or not f.is_file():
        continue
    if f.suffix == ".json":
        try:
            json.loads(f.read_text())
        except Exception as ex:
            err(f"{rel(f)}: invalid JSON ({ex})")
    elif f.suffix == ".py":
        try:
            compile(f.read_text(), str(f), "exec")
        except Exception as ex:
            err(f"{rel(f)}: {str(ex).splitlines()[-1]}")
    elif f.name.endswith((".py.txt", ".apex.txt", ".sh.txt")):
        err(f"{rel(f)}: stray .txt suffix")

for w in warns:
    print("WARN ", w)
for e in errors:
    print("ERROR", e)
print(f"{len(errors)} error(s), {len(warns)} warning(s)")
sys.exit(1 if errors else 0)
