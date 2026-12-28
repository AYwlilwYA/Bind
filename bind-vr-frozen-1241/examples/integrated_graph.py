"""One source graph containing closures, task workers, collections and durable pay.

The durable activation receives *serialized completed task results*, not live
Python frames. This is an explicit business handoff, not transparent
checkpoint/resume of an in-flight worker.
"""
from pathlib import Path
import json
from examples.build_examples import const as C, ref as R, prim as P, call as Call, record as Rec, bind as B, end as End, once as If, D, graph
from examples.payment_graph import build as pay

def build():
    composite=json.loads((Path(__file__).parent/"composite_tasks.json").read_text())
    defs={**composite["defs"],**pay()["defs"]}
    defs["Integrated.step"]=D({"state":"any","event":"any"},"any",[
        If(P("eq",P("get",R("event"),C("kind")),C("start")),[
            B("total",Call("List.sum",xs=P("get",R("state"),C("computed_values")))),
            B("decision",Call("Payment.step",state=R("state"),event=R("event"))),
            End(Rec(state=P("get",R("decision"),C("state")),commands=P("append",
                P("get",R("decision"),C("commands")),
                Rec(op=C("emit"),name=C("compute.total"),value=R("total")))))]),
        End(Call("Payment.step",state=R("state"),event=R("event")))])
    return graph("Integrated.step",defs)

if __name__=="__main__":
    (Path(__file__).parent/"integrated_vr.json").write_text(json.dumps(build(),ensure_ascii=False,indent=2,sort_keys=True)+"\n")
