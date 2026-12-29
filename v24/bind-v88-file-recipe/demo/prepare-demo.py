#!/usr/bin/env python3
"""Copy the exact installed original synthetic lesson inputs into a new local recipe directory.

No program is initialized, contract is bound or approved, and no host permission
or execution is requested. This is only lesson file preparation; use the actual
project file review/start commands to inspect and explicitly accept synthetic
test rules yourself. Do not use these rules as production authorization.
"""
import argparse, hashlib, json
from pathlib import Path

FILES = {
    "app.json": "bind-v86-file-workflow/fixtures/app.json",
    "policy.json": "bind-v86-file-workflow/fixtures/policy.json",
    "lock.json": "bind-v86-file-workflow/fixtures/lock.json",
    "property-template.json": "bind-v88-file-recipe/demo/property-template.json",
    "finite-normal.csv": "bind-v86-file-workflow/fixtures/inputs/normal.csv",
    "new-small.csv": "bind-v87-property-file/fixtures/new-small.csv",
    "new-medium.csv": "bind-v87-property-file/fixtures/new-medium.csv",
    "library/Bind.Std@9.json": "v15-standard-library/stdlib/Bind.Std@9.json",
    "library/Bind.IO.InputCursor@1.json": "bind-v51-stdlib-path/library/Bind.IO.InputCursor@1.json",
    "library/Bind.IO.OutputCursor@1.json": "bind-v44-stdlib-output/library/Bind.IO.OutputCursor@1.json",
    "library/Bind.Config.Input@1.json": "bind-v58-stdlib-config/library/Bind.Config.Input@1.json",
    "library/Example.InventoryCSV@1.json": "bind-v60-stdlib-csv-codec/examples/Example.InventoryCSV@1.json",
}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bind", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    cli = args.bind.resolve(strict=True)
    root = cli.parent.parent
    manifest_path = cli.parent / "PACK-MANIFEST.json"
    manifest = json.loads(manifest_path.read_bytes())
    entry = str(cli.relative_to(root))
    if manifest["entry"] != entry:
        raise ValueError("Exact installed entry manifest required")
    rows = manifest["files"]
    def verified(path):
        f = root / path
        if not f.is_file() or f.resolve() != f:
            raise ValueError(f"Exact installed regular file required: {path}")
        raw = f.read_bytes()
        r = rows[path]
        if (sha(raw), len(raw), oct(f.stat().st_mode & 0o777)) != (r["sha256"], r["bytes"], r["mode"]):
            raise ValueError(f"Installed file identity differs: {path}")
        return raw
    verified(entry)
    prepared = {name: verified(src) for name, src in FILES.items()}
    dest = args.directory.absolute()
    if not dest.parent.is_dir() or dest.parent.resolve() != dest.parent or dest.is_relative_to(root):
        raise ValueError("New directory outside installed kit, with physical existing parent required")
    # mkdir is exclusive. No existing files are modified. On disk error a
    # partial new directory may remain; never silently delete or overwrite it.
    dest.mkdir(mode=0o700, exist_ok=False)
    for name, raw in prepared.items():
        f = dest / name
        f.parent.mkdir(exist_ok=True)
        with f.open("xb") as stream:
            stream.write(raw)
    def row(name):
        return {"path":name, "sha256":sha(prepared[name])}
    recipe = {"schema":"bind-file-project-recipe-v1","entry":"filter","grant":"stdlib-stream",
              "application":row("app.json"),"policy":row("policy.json"),"library_lock":row("lock.json"),
              "property_template":row("property-template.json"),
              "libraries":[row(n) for n in sorted(prepared) if n.startswith("library/")]}
    with (dest/"recipe.json").open("x",encoding="utf-8") as stream:
        json.dump(recipe,stream,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    print(json.dumps({"ok":True,"recipe":str(dest/"recipe.json"),
                      "approval_granted":False,"host_granted":False,"workspace_created":False,
                      "next":"bind project file review --recipe "+str(dest/"recipe.json")},ensure_ascii=False))
if __name__ == "__main__":
    main()
