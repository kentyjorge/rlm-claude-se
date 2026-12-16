"""Rebuild the RC-82 project from rc82-billing-source.json (plain-text bundle) and verify its checksum.
Usage: python3 unpack.py rc82-billing-source.json ./rc82-billing"""
import hashlib, json, os, sys
src, dst = sys.argv[1], sys.argv[2]
b = json.load(open(src, encoding="utf-8"))
h = hashlib.sha256()
for f in sorted(b["files"], key=lambda f: f["path"]):
    h.update(f["path"].encode()); h.update(f["content"].encode())
    p = os.path.join(dst, f["path"]); os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    open(p, "w", encoding="utf-8").write(f["content"])
print(f"Wrote {len(b['files'])} files to {dst}")
print("Checksum OK" if h.hexdigest() == b["sha256"] else "CHECKSUM MISMATCH")
