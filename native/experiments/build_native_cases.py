"""Author portable Bind JSON cases used identically by the two native backends
and the frozen Python reference. This is source generation, not evaluation.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def C(x):return {"op":"const","value":x}
def R(x):return {"op":"ref","id":x}
def P(name,*args):return {"op":"prim","name":name,"args":list(args)}
def B(t,v):return {"op":"bind","target":t,"value":v}
def E(v):return {"op":"end","value":v}
def Call(t,**kw):return {"op":"call","target":t,"args":[{"port":k,"value":v} for k,v in kw.items()]}
def Rec(**kw):return {"op":"record","fields":kw}
def L(*args):return {"op":"list","items":list(args)}
def If(cond,yes,no=()):return {"op":"activate","mode":"once","cond":cond,"body":list(yes),"else":list(no)}
def D(params,returns,body,types=None):
    d={"params":params,"returns":returns,"body":body}
    if types:d["type_params"]=types
    return d

def graph(entry,defs):return {"schema":1,"entry":entry,"defs":defs}

def core():
    cell={"cell":"i64"}
    # Argument array evaluates b first (write5 and return7), then a (read5);
    # stable ports bind named values even though declaration order is a,b.
    return graph("main",{
        "Diff":D({"a":"i64","b":"i64"},"i64",[E(P("sub",R("a"),R("b")))]),
        "Write":D({"cell":cell,"x":"i64"},"i64",[B("written",P("write",R("cell"),R("x"))),E(C(7))]),
        "Read":D({"cell":cell},"i64",[E(P("read",R("cell")))]),
        "Identity":D({"value":"T"},"T",[E(R("value"))],["T"]),
        "main":D({},"any",[
            B("cell",P("alloc",C(0))),
            B("ordered",Call("Diff",b=Call("Write",cell=R("cell"),x=C(5)),a=Call("Read",cell=R("cell")))),
            B("x",C(3)),B("x",None),B("x",C(4)),
            E(Rec(ordered=R("ordered"), rebound=R("x"),
                  exact=P("add",C(9223372036854775806),C(1)),
                  unicode=P("concat",C("你好"),C("🧪")),
                  length=P("len",C("你好🧪")),
                  collection=P("remove",P("append",L(C(1),C(2)),C(3)),C(1)),
                  generic_text=Call("Identity",value=C("text")),
                  generic_i64=Call("Identity",value=C(17)),
                  boolean=P("eq",C(True),C(True)), unit=C(None)))])
    })

def trap():
    return graph("main",{"main":D({"op":"text","a":"i64","b":"i64"},"i64",[
        If(P("eq",R("op"),C("div")),[E(P("div",R("a"),R("b")))],[E(P("add",R("a"),R("b")))])])})

if __name__=="__main__":
    for name,obj in [("native_core",core()),("native_traps",trap())]:
        (ROOT/"examples"/(name+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
