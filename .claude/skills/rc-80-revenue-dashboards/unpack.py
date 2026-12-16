"""Rebuilds the Revenue Dashboards Salesforce DX project from revenue-dashboards-source.json.
Usage: python3 unpack.py revenue-dashboards-source.json [target_dir]   (default target: ./revenue-reporting)"""
import hashlib, json, os, sys

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bundle = json.load(open(sys.argv[1], encoding="utf-8"))
    target = sys.argv[2] if len(sys.argv) > 2 else "revenue-reporting"
    if bundle.get("format") != 1:
        sys.exit("Unsupported bundle format")
    digest = hashlib.sha256()
    for rel in sorted(bundle["files"]):
        if rel.startswith(("/", "..")) or "/../" in rel:
            sys.exit(f"Unsafe path in bundle: {rel}")
        content = bundle["files"][rel]
        path = os.path.join(target, rel)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            fh.write(content)
        digest.update(rel.encode() + b"\0" + content.encode("utf-8") + b"\0")
    print(f"Wrote {len(bundle['files'])} files to {target}")
    print(f"SHA-256: {digest.hexdigest()}")
    if bundle.get("sha256") and bundle["sha256"] != digest.hexdigest():
        sys.exit("Checksum mismatch: the bundle may be corrupted")
    print("Checksum OK" if bundle.get("sha256") else "")

if __name__ == "__main__":
    main()
