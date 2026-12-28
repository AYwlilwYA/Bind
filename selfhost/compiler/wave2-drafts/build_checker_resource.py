"""Mechanical compiler-source graph wiring for wave2 resource accounting.

Reads only authored compiler component graphs (never a compilation input).
Adds explicit work edges/receipts to known checker implementation functions.
All counts, comparisons and recursion are executed by authored Bind definitions.
The frozen first-wave checker and prior standalone meter remain unchanged.
"""
import copy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=copy.deepcopy(json.loads((HERE/"checker_exits.json").read_text())["defs"])
meter=json.loads((HERE.parent/"resource_meter.json").read_text())["defs"]
# Only the actual metering helpers are internal checker components.
for name,g in meter.items():
    if name.startswith("check.meter."):D[name]=copy.deepcopy(g)
def C(x):return {"op":"const","value":x}
def R(k):return {"op":"ref","id":k}
def P(n,*xs):return {"op":"prim","name":n,"args":list(xs)}
def K(n,**xs):return {"op":"call","target":n,"args":[{"port":k,"value":v} for k,v in xs.items()]}
def B(k,x):return {"op":"bind","target":k,"value":x}
def E(x):return {"op":"end","value":x}
def Once(c,*body,other=None):return {"op":"activate","mode":"once","cond":c,"body":list(body),**({"else":other} if other is not None else {})}
def Keep(c,*body):return {"op":"activate","mode":"keep","cond":c,"body":list(body)}
def Rec(**xs):return {"op":"record","fields":xs}
def G(x,k):return P("get",x,C(k) if isinstance(k,str) else k)
def Has(x,k):return P("has",x,C(k) if isinstance(k,str) else k)
def Eq(a,b):return P("eq",a,b)
def And(a,b):return P("and",a,b)
def Not(a):return P("not",a)
def Le(a,b):return P("le",a,b)
def Lt(a,b):return P("lt",a,b)
def Add(a,b):return P("add",a,b)
def Sub(a,b):return P("sub",a,b)
def Len(a):return P("len",a)
def Keys(a):return P("keys",a)
def prop(k):return Once(Not(G(R(k),"ok")),E(R(k)))
def err(p,msg):return Rec(ok=C(False),code=C("E_RESOURCE"),path=p,error=C(msg))
def guard(c,p,msg):return Once(Not(c),E(err(p,msg)))
def fn(n,ps,*body):
    D[n]={"params":{k:"any" for k in ps},"returns":"any","body":list(body)}
def meter_call(x,p,nlim=C(16384),blim=C(1048576)):
    return K("check.meter.walk",x=x,nlim=nlim,blim=blim,depth=C(0),p=p)
def add_budget(w,n,b):return Rec(nodes=Sub(G(w,"nodes"),n),bytes=Sub(G(w,"bytes"),b))

# One consumed type metric; result work is an immutable ordinary record.
fn("check.meter.consume_type",["t","work","p"],
   B("z",meter_call(R("t"),R("p"))),prop("z"),
   guard(And(Le(G(R("z"),"nodes"),G(R("work"),"nodes")),
             Le(G(R("z"),"bytes"),G(R("work"),"bytes"))),R("p"),"cumulative derived type work exceeds limit"),
   E(Rec(ok=C(True),work=add_budget(R("work"),G(R("z"),"nodes"),G(R("z"),"bytes")))))
# A map entry adds exactly one key node + eight bytes + key UTF8, then the
# contained type rooted at depth zero. No extra envelope map node.
fn("check.meter.entry",["key","t","work","p"],
   guard(And(Le(C(1),G(R("work"),"nodes")),Le(C(8),G(R("work"),"bytes"))),R("p"),"logical type/environment work exceeds limit"),
   B("z",K("check.meter.text_bytes_bounded",x=R("key"),limit=Sub(G(R("work"),"bytes"),C(8)),p=R("p"))),prop("z"),
   B("work",add_budget(R("work"),C(1),Add(C(8),G(R("z"),"bytes")))),
   B("z",meter_call(R("t"),R("p"),G(R("work"),"nodes"),G(R("work"),"bytes"))),prop("z"),
   E(Rec(ok=C(True),work=add_budget(R("work"),G(R("z"),"nodes"),G(R("z"),"bytes")))))
fn("check.meter.consume_env",["env","work","p"],
   # Each field costs at least two nodes, allowing early rejection of very
   # wide environments without allocating a complete key list.
   guard(Le(P("mul",Len(R("env")),C(2)),G(R("work"),"nodes")),R("p"),"cumulative environment work exceeds limit"),
   B("ks",Keys(R("env"))),B("i",C(0)),
   Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
        B("z",K("check.meter.entry",key=R("k"),t=G(R("env"),R("k")),work=R("work"),p=R("p"))),
        prop("z"),B("work",G(R("z"),"work")),B("i",Add(R("i"),C(1)))),
   E(Rec(ok=C(True),work=R("work"))))

# Split the old expression function into raw inference and metered wrapper.
D["check.expr_raw"]=D.pop("check.expr")
threaded={"check.expr_raw","check.prim","check.call_expr","check.block"}
targets=threaded|{"check.expr"}
for f in threaded:D[f]["params"]["work"]="any"

def direct_call(x):
    return isinstance(x,dict) and x.get("op")=="call" and x.get("target") in targets

def add_work(call):
    assert not any(e["port"]=="work" for e in call["args"])
    call["args"].append({"port":"work","value":R("work")})

def wire(body,which):
    """Mechanical pass on authored checker implementation only.

    A success receipt with work is connected to the next compiler activation;
    no compilation input is inspected here. Early errors end immediately.
    """
    result=[]
    for stmt in body:
        stmt=copy.deepcopy(stmt)
        op=stmt["op"]
        if op=="activate":
            stmt["body"]=wire(stmt["body"],which)
            if "else" in stmt:stmt["else"]=wire(stmt["else"],which)
        if op=="bind" and direct_call(stmt.get("value")):
            add_work(stmt["value"])
            result.extend([stmt,prop(stmt["target"]),B("work",G(R(stmt["target"]),"work"))])
            continue
        if op=="end":
            value=stmt["value"]
            if direct_call(value):add_work(value)
            elif which=="check.expr_raw" and value.get("op")=="call" and value.get("target")=="check.literal":
                result.extend([B("$literal_result",value),prop("$literal_result"),
                               E(Rec(ok=C(True),type=G(R("$literal_result"),"type"),work=R("work")))])
                continue
            elif which in threaded and value.get("op")=="record" and value.get("fields",{}).get("ok")==C(True):
                # Only successful type or block receipts are threaded. Error
                # receipts and raw primitive helper values stay unchanged.
                if "type" in value["fields"] or "ended" in value["fields"]:
                    value["fields"]["work"]=R("work")
        result.append(stmt)
    return result
for f in threaded:
    D[f]["body"]=wire(D[f]["body"],f)

fn("check.expr",["x","env","defs","p","work"],
   B("z",K("check.expr_raw",x=R("x"),env=R("env"),defs=R("defs"),p=R("p"),work=R("work"))),prop("z"),
   B("t",G(R("z"),"type")),
   B("m",K("check.meter.consume_type",t=R("t"),work=G(R("z"),"work"),p=R("p"))),prop("m"),
   E(Rec(ok=C(True),type=R("t"),work=G(R("m"),"work"))))
D["check.block"]["body"][:0]=[B("$env_cost",K("check.meter.consume_env",env=R("env"),work=R("work"),p=R("p"))),prop("$env_cost"),B("work",G(R("$env_cost"),"work"))]

# Type declaration preflight at the header's exact shape/type path. Type
# validation remains the original independently authored algorithm.
def header_meter(body):
    out=[]
    for stmt in body:
        stmt=copy.deepcopy(stmt)
        if stmt["op"]=="activate":
            stmt["body"]=header_meter(stmt["body"])
            if "else" in stmt:stmt["else"]=header_meter(stmt["else"])
        if stmt["op"]=="bind" and stmt.get("value",{}).get("op")=="call" and stmt["value"].get("target")=="check.type":
            args={x["port"]: x["value"] for x in stmt["value"]["args"]}
            out.extend([B("$type_limit",meter_call(args["t"],args["p"])),prop("$type_limit")])
        out.append(stmt)
    return out
D["check.header"]["body"]=header_meter(D["check.header"]["body"])

# Record inference adds one field at a time, preflighting the logical
# projected field structure BEFORE Put creates an expanded map. The final
# wrapper is measured as part of expr's normal metric.
def record_preflight(body):
    out=[]
    for stmt in body:
        stmt=copy.deepcopy(stmt)
        if stmt["op"]=="activate":
            stmt["body"]=record_preflight(stmt["body"])
            if "else" in stmt:stmt["else"]=record_preflight(stmt["else"])
        # Only record-building blocks in literal/expr_raw use this exact out
        # local; their value is a known pure check.empty() constructor.
        if stmt["op"]=="bind" and stmt["target"]=="out" and stmt.get("value",{}).get("target")=="check.empty":
            out.extend([stmt,B("$record_budget",C({"nodes":16384,"bytes":1048576}))])
            continue
        if stmt["op"]=="bind" and stmt["target"]=="out" and stmt.get("value",{}).get("name")=="put":
            operands=stmt["value"]["args"]
            out.extend([B("$entry_cost",K("check.meter.entry",key=operands[1],t=operands[2],work=R("$record_budget"),p=R("p"))),
                        prop("$entry_cost"),B("$record_budget",G(R("$entry_cost"),"work"))])
        out.append(stmt)
    return out
for f in ("check.literal","check.expr_raw"):D[f]["body"]=record_preflight(D[f]["body"])

# Canonical entry fixed budget; internal with_budget permits *smaller* budgets
# for tests, not caller/source-controlled increases in production.
D["check.with_budget"]=D.pop("check")
D["check.with_budget"]["params"]["work"]="any"
D["check.with_budget"]["body"]=wire(D["check.with_budget"]["body"],"check.with_budget")
D["check.with_budget"]["body"][:0]=[
    guard(And(P("is_record",R("work")),And(Has(R("work"),"nodes"),Has(R("work"),"bytes"))),C("$"),"invalid checker budget"),
    guard(And(P("is_i64",G(R("work"),"nodes")),P("is_i64",G(R("work"),"bytes"))),C("$"),"invalid checker budget"),
    guard(And(And(Le(C(0),G(R("work"),"nodes")),Le(G(R("work"),"nodes"),C(2000000))),
              And(Le(C(0),G(R("work"),"bytes")),Le(G(R("work"),"bytes"),C(67108864)))),C("$"),"invalid checker budget")]
fn("check",["source"],E(K("check.with_budget",source=R("source"),work=C({"nodes":2000000,"bytes":67108864}))))

(HERE/"checker_resource_exits.json").write_text(json.dumps({"schema":1,"entry":"check","defs":D},sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")
