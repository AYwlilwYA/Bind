"""Assemble three ordinary authored Bind compiler components by stable DefID.

Only graph assembly, no source-program translation or target evaluation.
The master implementation explicitly executes check -> lower -> codegen.
"""
import json
from pathlib import Path
HERE=Path(__file__).parent
defs={}
for name in ("checker","lowerer","codegen"):
    component=json.loads((HERE/f"{name}.json").read_text())
    if set(defs).intersection(component["defs"]):raise ValueError("duplicate stable compiler definition")
    defs.update(component["defs"])
def C(v):return {"op":"const","value":v}
def R(k):return {"op":"ref","id":k}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def Call(target,**args):return {"op":"call","target":target,"args":[{"port":k,"value":v} for k,v in args.items()]}
def B(k,v):return {"op":"bind","target":k,"value":v}
def End(v):return {"op":"end","value":v}
def require(cond,result):return {"op":"activate","mode":"once","cond":cond,"body":[End(result)],"else":[]}
defs["compile"]={"params":{"source":"any"},"returns":"any","body":[
    B("checked",Call("check",source=R("source"))),
    require(P("not",P("get",R("checked"),C("ok"))),R("checked")),
    B("ir",Call("lower",source=R("source"))),
    require(P("has",R("ir"),C("ok")),R("ir")),
    End(Call("codegen",ir=R("ir")))
]}
(HERE/"master.json").write_text(json.dumps({"schema":1,"entry":"compile","defs":defs},ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n")
