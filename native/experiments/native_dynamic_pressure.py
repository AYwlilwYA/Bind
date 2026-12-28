"""Run the actual native scheduler on the unchanged frozen VR pressure graph.
Uses frozen Python only to emit source JSON, never to execute native workloads.
Each scenario gets a fresh C++ process; no aggregate peak RSS.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE", ROOT.parent/"bind-vr-frozen-1241")).resolve()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sizes",nargs="+",type=int,default=[0,1,100,10000,100000])
    p.add_argument("--wait-sizes",nargs="+",type=int,default=[10000,100000])
    p.add_argument("--binary",type=Path,default=ROOT/"build/native-dynamic-pressure")
    args=p.parse_args()
    spec=importlib.util.spec_from_file_location("frozen_dynamic_pressure",REF/"experiments/dynamic_pressure.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    failures=0
    with tempfile.TemporaryDirectory() as tmp:
        for waiting,sizes in ((False,args.sizes),(True,args.wait_sizes)):
            canonical=json.dumps(module.graph(waiting),sort_keys=True,separators=(",",":")).encode()
            source=Path(tmp)/("waiting.json" if waiting else "no_wait.json");source.write_bytes(canonical)
            for size in sizes:
                completed=subprocess.run([str(args.binary.resolve()),str(source),str(size),str(int(waiting))],
                                          text=True,capture_output=True,timeout=240)
                raw=completed.stdout if completed.returncode==0 else completed.stderr
                try:result=json.loads(raw)
                except (ValueError,TypeError):result={"passed":False,"size":size,"waiting":waiting,"message":raw[-2000:],"returncode":completed.returncode}
                failures+=not result["passed"]
                result["source_sha256"]=hashlib.sha256(canonical).hexdigest();result["source_bytes"]=len(canonical)
                print(json.dumps(result,sort_keys=True),flush=True)
    return 1 if failures else 0
if __name__=="__main__":
    raise SystemExit(main())
