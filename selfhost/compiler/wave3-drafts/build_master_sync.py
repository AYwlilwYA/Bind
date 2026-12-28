"""Mechanical stable-ID assembly; all compiler semantics execute in Bind."""
import json
from pathlib import Path
HERE=Path(__file__).parent
D={}
for p in (HERE.parent/"wave2-drafts/checker_sync.json",HERE/"lowerer.json",HERE.parent/"wave2-drafts/codegen_sync_units.json"):
    g=json.loads(p.read_text())
    for k,v in g["defs"].items():
        # Standalone lowerer includes the checker so its public entry cannot
        # accept an untrusted external effect map. In the combined program,
        # merge exactly identical definitions once, reject any conflict.
        if k in D and D[k]!=v:raise ValueError("conflicting compiler DefID "+k)
        D[k]=v
def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def Call(target,**args):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v):return {"op":"end","value":v}
def guard(cond,value):return {"op":"activate","mode":"once","cond":cond,"body":[End(value)],"else":[]}
assert "compile" not in D
D["compile"]={"params":{"source":"any"},"returns":"any","body":[
    B("checked",Call("check",source=R("source"))),
    guard(P("not",P("get",R("checked"),C("ok"))),R("checked")),
    B("ir",Call("lower.with_effects",source=R("source"),effects=P("get",R("checked"),C("effects")))),
    guard(P("has",R("ir"),C("ok")),R("ir")),
    End(Call("codegen",ir=R("ir")))
]}
(HERE/"master_sync_units.json").write_text(json.dumps({"schema":1,"entry":"compile","defs":D},sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")
