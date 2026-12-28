"""Mechanical source assembly of the isolated synchronous wave2 compiler."""
import json
from pathlib import Path
HERE=Path(__file__).parent
defs={}
for name in ("checker_generics","lowerer","codegen_sync_wave2"):
    g=json.loads((HERE/f"{name}.json").read_text())
    if set(defs).intersection(g["defs"]):raise ValueError("duplicate compiler DefID")
    defs.update(g["defs"])
# Keep the exact already-approved first-wave entry dispatch; it calls the
# wave2 definitions with the same stable port interfaces.
entry=json.loads((HERE.parent/"master.json").read_text())["defs"]["compile"]
if "compile" in defs:raise ValueError("duplicate compiler entry")
defs["compile"]=entry
(HERE/"master_sync_wave2.json").write_text(json.dumps({"schema":1,"entry":"compile","defs":defs},ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
