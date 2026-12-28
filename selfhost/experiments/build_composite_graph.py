"""Construct the native-v1 integration fixture from the immutable VR graph.

The asynchronous Wave still executes Worker with real timeout/retry. A
non-suspending OS worker calls the *same* core definition through normal
stable-ID ports; the native thread adapter does not pretend to run timers.
This generator is fixture authorship, not an evaluator or native backend.
"""
import json
import os
from pathlib import Path
import copy

ROOT=Path(__file__).resolve().parents[1]
REF=Path(os.environ.get("BIND_VR_REFERENCE",str(ROOT.parent/"bind-vr-frozen-1241")))
def ref(s): return {"op":"ref","id":s}
def const(v): return {"op":"const","value":v}
def call(t,**args):
    return {"op":"call","target":t,"args":[{"port":p,"value":v} for p,v in args.items()]}
def end(v): return {"op":"end","value":v}
def source():
    g=json.loads((REF/"examples/integrated_vr.json").read_text())
    defs=g["defs"]
    original=defs["Worker"]
    assert [x["op"] for x in original["body"]]==["bind","activate","bind","atomic","end"]
    core=copy.deepcopy(original)
    core["params"]["retried"]="bool"
    core["body"]=core["body"][2:]
    defs["WorkerCore"]=core
    original["body"]=original["body"][:2]+[end(call("WorkerCore",f=ref("f"),id=ref("id"),counter=ref("counter"),retried=ref("retried")))]
    defs["ThreadWorker"]={"params":copy.deepcopy(original["params"]),"returns":"any",
          "body":[end(call("WorkerCore",f=ref("f"),id=ref("id"),counter=ref("counter"),retried=const(False)))]}
    # Explicit pure entry for independently checking retained old closures.
    defs["CallWork"]={"params":{"f":"any","n":"i64"},"returns":"i64","body":[end(
        {"op":"invoke","value":ref("f"),"args":[{"port":"n","value":ref("n")} ]})]}
    return g

if __name__=="__main__":
    path=ROOT/"examples/native_integrated.json"
    path.write_text(json.dumps(source(),ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
