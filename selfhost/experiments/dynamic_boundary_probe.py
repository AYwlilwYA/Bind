"""Same graph into frozen Python reference and native public CLI.

This is a falsification probe, not a claim that a dynamic boundary proves
business correctness. The two programs differ only in the actual closure
signature (i64 versus text) while preserving the remaining stable port ID.
"""
from pathlib import Path
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT.parent / "bind-vr-frozen-1241"

def C(v): return {"op":"const","value":v}
def R(i): return {"op":"ref","id":i}
def Call(i, **w): return {"op":"call","target":i,"args":[{"port":k,"value":v} for k,v in w.items()]}
def F(p,t,b,**extra): return {"params":p,"returns":t,"body":[{"op":"end","value":b}],**extra}
def graph(actual):
    ctype={"closure":{"params":{"x":"i64"},"returns":"i64"}}
    closure={"op":"closure","target":"actual","captures":[]}
    return {"schema":1,"entry":"main","defs":{
        "actual":F({"x":actual},actual,R("x")),
        "erase":F({"v":"any"},"any",R("v")),
        "consume":F({"f":ctype},"bool",C(True)),
        "main":F({},"bool",Call("consume",f=Call("erase",v=closure))),
    }}

def generic_ref_graph():
    return {"schema":1,"entry":"main","defs":{
        "erase":F({"v":"any"},"any",R("v")),
        "require_same":F({"a":"T","b":"T"},"bool",C(True),type_params=["T"]),
        "main":F({},"bool",Call("require_same",
            a=Call("erase",v={"op":"prim","name":"alloc","args":[C(5)]}),
            b=Call("erase",v=C("not a cell")))),
    }}

def run(cmd,cwd):
    p=subprocess.run(cmd,cwd=cwd,text=True,capture_output=True,timeout=20)
    try:r=json.loads(p.stdout)
    except json.JSONDecodeError:raise RuntimeError(f"bad receipt: {p.returncode} {p.stdout} {p.stderr}")
    return {"exit":p.returncode,"receipt":r}

def main():
    results={}
    with tempfile.TemporaryDirectory(prefix="bind-dynamic-boundary-") as d:
        path=Path(d)/"g.json"
        for name,g in [("matching_closure",graph("i64")),("mismatched_closure",graph("text")),("generic_ref_then_text",generic_ref_graph())]:
            path.write_text(json.dumps(g),encoding="utf-8")
            results[name]={
                "python_check":run(["python3","-m","runtime.cli","--compact","check",str(path)],REFERENCE),
                "python_run":run(["python3","-m","runtime.cli","--compact","run",str(path)],REFERENCE),
                "native_check":run([str(ROOT/"build"/"bind"),"check",str(path)],ROOT),
                "native_run":run([str(ROOT/"build"/"bind"),"run",str(path)],ROOT),
            }
    print(json.dumps(results,ensure_ascii=False,indent=2,sort_keys=True))
if __name__=="__main__":main()
