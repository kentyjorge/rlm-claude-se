#!/usr/bin/env python3
"""Convert the mechanical RC-00 files from mesh to the Claude layout (see docs/sync-from-mesh-mesh-rev.md).

Usage:
  python3 -I scripts/sync_rc00.py registry <mesh-rc-00-dir> [--out FILE]   # recipe-registry.json
  python3 -I scripts/sync_rc00.py files <mesh-rc-00-dir>                   # data files + scripts, written in place

`registry` writes the converted registry to --out (default: stdout). `files` rewrites, in
.claude/skills/rc-00-demo-orchestrator/: demo-spec.template.json, demo-spec.example.json,
state-ledger.template.json, click-path.capture.example.json, click-path-scenes.md,
demo-script.template.md, intake-mapping.template.md and the .py.txt scripts (to .py).
Hand-ported files (SKILL.md, reference.md, a0-playbook.md, menu.md, placeholder-map.md, gap-backlog.md,
agents) are NOT touched: diff them against mesh by hand.
Registry conversion: entry `slug` -> `folder` (.claude/skills/<dir>), knowledge `stem` -> `folder`
(knowledge/<dir>), /workspace paths -> .demo, .refs -> .claude/skills. The `_about` and
`knowledgeResolution` prose stay Claude-specific (taken from the current registry).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".claude" / "skills"
KNOW = ROOT / "knowledge"
CURRENT = SKILLS / "rc-00-demo-orchestrator" / "recipe-registry.json"


MESH_RECIPES = None  # set in main(): mesh recipes/ dir, used when a skill folder is not created yet


def skill_dir(rc):
    pre = rc.lower() + "-"
    hits = sorted(p.name for p in SKILLS.iterdir() if p.name.startswith(pre))
    if not hits and MESH_RECIPES:
        hits = sorted(p.name for p in MESH_RECIPES.iterdir() if p.name.startswith(pre))
    return hits[0] if hits else None


def know_dir(rc):
    pre = rc.lower() + "-"
    hits = sorted(p.name for p in KNOW.iterdir() if p.name.startswith(pre))
    return hits[0] if hits else None


def fix_text(s):
    s = s.replace("/workspace/shared/revcloud-demo", ".demo")
    s = re.sub(r"/workspace/(A\d)", r".demo/\1", s)
    s = s.replace("/workspace/.refs", ".claude/skills")
    return s


def walk(o):
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v) for v in o]
    if isinstance(o, str):
        return fix_text(o)
    return o


def convert_registry(src, out):
    global MESH_RECIPES
    MESH_RECIPES = src.resolve().parent.parent
    raw = json.loads(src.read_text())
    slugs = {e["slug"]: e["rcId"] for e in raw["entries"] if e.get("slug") and e.get("rcId")}
    mesh = walk(raw)
    cur = json.loads(CURRENT.read_text())
    for e in mesh["entries"]:
        e.pop("slug", None)
        if e.get("kind") == "recipe" and e.get("rcId"):
            d = skill_dir(e["rcId"])
            if d:
                e["folder"] = ".claude/skills/" + d
            else:
                e["folder"] = None
                print("WARN no skill folder for", e["rcId"], file=sys.stderr)
    for k in mesh["knowledge"]:
        k.pop("stem", None)
        d = know_dir(k["rcId"])
        if d:
            k["folder"] = "knowledge/" + d
        else:
            print("WARN no knowledge folder for", k["rcId"], file=sys.stderr)
    # Claude-only knowledge item: the former K19 how-to, kept under K30 (mesh owns K19 = billing)
    k30 = know_dir("RC-K30")
    if k30 and not any(k["rcId"] == "RC-K30" for k in mesh["knowledge"]):
        mesh["knowledge"].append({
            "rcId": "RC-K30",
            "displayName": "RC-K30 Knowledge · Usage Product Setup Guide (ordered walkthrough; Claude-only)",
            "files": ["usage-product-setup-guide.md"],
            "readers": ["A2"],
            "folder": "knowledge/" + k30,
        })
    text0 = json.dumps(mesh)
    for slug, rc in slugs.items():
        d = skill_dir(rc)
        if d:
            text0 = text0.replace(".refs/" + slug, ".claude/skills/" + d)
    mesh = json.loads(text0)
    for e in mesh["entries"]:  # tools[].playbookRows are "<mesh slug>/<file>" paths
        for t in e.get("tools") or []:
            rows = []
            for r in t.get("playbookRows", []):
                head, _, tail = r.partition("/")
                rc = slugs.get(head)
                d = skill_dir(rc) if rc else None
                rows.append(f".claude/skills/{d}/{tail}" if d else r)
            t["playbookRows"] = rows
    mesh["_about"] = cur["_about"]
    mesh["knowledgeResolution"] = cur["knowledgeResolution"]
    for r in mesh["styleReferences"]:  # neutral name
        r["name"] = r["name"].replace("Marco ", "")
        r["stem"] = r["stem"].replace("marco-", "")
    text = json.dumps(mesh, indent=2, ensure_ascii=False) + "\n"
    if out:
        Path(out).write_text(text)
    else:
        sys.stdout.write(text)


def convert_files(mesh_dir):
    global MESH_RECIPES
    MESH_RECIPES = mesh_dir.resolve().parent
    dest = SKILLS / "rc-00-demo-orchestrator"
    raw = json.loads((mesh_dir / "recipe-registry.json").read_text())
    slugs = {e["slug"]: e["rcId"] for e in raw["entries"] if e.get("slug") and e.get("rcId")}

    def conv(t):
        t = fix_text(t)
        for slug, rc in slugs.items():
            d = skill_dir(rc)
            if d:
                t = t.replace(".refs/" + slug, ".claude/skills/" + d)
        return t

    for name in ("demo-spec.template.json", "demo-spec.example.json", "state-ledger.template.json",
                 "click-path.capture.example.json", "click-path-scenes.md", "demo-script.template.md",
                 "intake-mapping.template.md"):
        t = conv((mesh_dir / name).read_text())
        if name == "state-ledger.template.json":
            t = t.replace('"folder": "/workspace/Atlas"', '"folder": ".demo/A0"')
        (dest / name).write_text(t)
        print("wrote", name)
    for f in sorted(mesh_dir.glob("*.py.txt")):
        t = f.read_text()
        if f.name in ("build_click_path.py.txt",):
            t = conv(t).replace("[--recipe-dir /workspace/.refs]", "[--recipe-dir .]")
        # org_truth/preflight/etc. carry their own path docs; apply the same path rules
        else:
            t = conv(t)
        (dest / f.name[:-4]).write_text(t)
        print("wrote", f.name[:-4], "(review the diff: claude-only edits such as $ORG may need re-applying)")


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("registry", "files"):
        sys.exit(__doc__)
    mesh_dir = Path(sys.argv[2])
    if sys.argv[1] == "registry":
        out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
        convert_registry(mesh_dir / "recipe-registry.json", out)
    else:
        convert_files(mesh_dir)


if __name__ == "__main__":
    main()
