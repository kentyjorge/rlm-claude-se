#!/usr/bin/env python3
"""Fail if a skill uses a {{TOKEN}} / <<TOKEN>> not documented in placeholder-map.md or recipe-registry.json.

Ignores `__DEFAULT__` (a literal in a flexipage) and CamelCase {{Token}} (Word-template merge tokens) and the private/ folder.
Run: python3 -I scripts/check_placeholders.py
"""
import re, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
skills = root / ".claude" / "skills"
doc = skills / "rc-00-demo-orchestrator"
known = (doc / "placeholder-map.md").read_text() + (doc / "recipe-registry.json").read_text()
pat = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}|<<[A-Z][A-Z0-9_]*>>|__[A-Z][A-Z0-9_]*[A-Z0-9]__")
missing = {}
for f in skills.rglob("*"):
    if not f.is_file() or f.suffix in {".pdf", ".docx", ".xlsx", ".png"}:
        continue
    try:
        text = f.read_text()
    except UnicodeDecodeError:
        continue
    for t in set(pat.findall(text)):
        if t not in known and t != "__DEFAULT__":
            missing.setdefault(t, []).append(str(f.relative_to(root)))
for t, fs in sorted(missing.items()):
    print(f"UNMAPPED {t}: {', '.join(fs[:3])}")
print(f"{len(missing)} unmapped token(s)")
sys.exit(1 if missing else 0)
