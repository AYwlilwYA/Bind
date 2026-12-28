"""Independent wave2 rank-1 checker extension, mechanical authored graph wiring.
No first-wave file is modified; no source compilation input is interpreted here.
"""
import copy,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=copy.deepcopy(json.loads((HERE/"checker_resource_exits.json").read_text())["defs"])
def C(x):return {"op":"const","value":x}
def R(k):return {"op":"ref","id":k}
def P(n,*xs):return {"op":"prim","name":n,"args":list(xs)}
def K(n,**xs):return {"op":"call","target":"check."+n,"args":[{"port":k,"value":v} for k,v in xs.items()]}
def B(k,x):return {"op":"bind","target":k,"value":x}
def End(x):return {"op":"end","value":x}
def Once(c,*body,other=None):return {"op":"activate","mode":"once","cond":c,"body":list(body),**({"else":other} if other is not None else {})}
def Keep(c,*body):return {"op":"activate","mode":"keep","cond":c,"body":list(body)}
def Rec(**xs):return {"op":"record","fields":xs}
def G(x,k):return P("get",x,C(k) if isinstance(k,str) else k)
def Has(x,k):return P("has",x,C(k) if isinstance(k,str) else k)
def Put(x,k,v):return P("put",x,C(k) if isinstance(k,str) else k,v)
def Eq(a,b):return P("eq",a,b)
def And(a,b):return P("and",a,b)
def Or(a,b):return P("or",a,b)
def Not(a):return P("not",a)
def Lt(a,b):return P("lt",a,b)
def Add(a,b):return P("add",a,b)
def Len(a):return P("len",a)
def Keys(a):return P("keys",a)
def contains(xs,x):return K("contains",xs=xs,x=x)
def compat(a,b):return K("compatible",a=a,b=b)
def kind(t,k):return K("kind",x=t,k=C(k))
def prop(k):return Once(Not(G(R(k),"ok")),End(R(k)))
def guard(c,p,msg,code="E_TYPE"):return Once(Not(c),End(Rec(ok=C(False),code=C(code),path=p,error=C(msg))))
def ident(x):return And(P("is_text",x),Not(Eq(x,C(""))))
def inc(k="i"):return B(k,Add(R(k),C(1)))
def OK():return C({"ok":True})
def OKS(s):return Rec(ok=C(True),subs=s)
def OKT(t):return Rec(ok=C(True),type=t)
def fn(n,ps,*body):D["check."+n]={"params":{k:"any" for k in ps},"returns":"any","body":list(body)}

fn("vars",["f"],Once(Has(R("f"),"type_params"),End(G(R("f"),"type_params"))),End(C([])))
# Generic parameter names are stable symbolic identities, never inferred
# from spelling or guessed from a return result.
fn("check_vars",["vars","p"],
   guard(P("is_list",R("vars")),R("p"),"invalid type parameters"),
   B("seen",K("empty")),B("i",C(0)),
   Keep(Lt(R("i"),Len(R("vars"))),B("v",G(R("vars"),R("i"))),
        guard(ident(R("v")),R("p"),"invalid type parameter"),
        guard(Not(contains(C(["any","i64","bool","text","unit","group","task","context"]),R("v"))),R("p"),"type parameter shadows a primitive type"),
        guard(Not(Has(R("seen"),R("v"))),R("p"),"duplicate type parameter"),
        B("seen",Put(R("seen"),R("v"),C(True))),inc()),
   End(OK()))

# Ordinary substitution, performed only after projection succeeds.
# A mapped variable is replaced once, never transitively remapped.
fn("substitute_raw",["t","subs"],
   Once(P("is_text",R("t")),
        Once(Has(R("subs"),R("t")),End(G(R("subs"),R("t")))),End(R("t"))),
   Once(kind(R("t"),"list"),End(Rec(list=K("substitute_raw",t=G(R("t"),"list"),subs=R("subs"))))),
   Once(kind(R("t"),"cell"),End(Rec(cell=K("substitute_raw",t=G(R("t"),"cell"),subs=R("subs"))))),
   Once(kind(R("t"),"record"),
        B("r",G(R("t"),"record")),B("ks",Keys(R("r"))),B("out",K("empty")),B("i",C(0)),
        Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
             B("out",Put(R("out"),R("k"),K("substitute_raw",t=G(R("r"),R("k")),subs=R("subs")))),inc()),
        End(Rec(record=R("out")))),
   End(R("t")))
fn("substitute",["t","subs","p"],
   Once(Eq(Len(R("subs")),C(0)),End(OKT(R("t")))),
   B("z",K("meter.project",t=R("t"),subs=R("subs"),nlim=C(16384),blim=C(1048576),depth=C(0),p=R("p"))),prop("z"),
   End(OKT(K("substitute_raw",t=R("t"),subs=R("subs")))))

# Match declared formal type against actual inferred argument type, threading
# a one-way witness map. Conflicting T occurrences always reject.
fn("unify",["formal","actual","vars","subs","p"],
   Once(And(P("is_text",R("formal")),contains(R("vars"),R("formal"))),
        Once(Has(R("subs"),R("formal")),
             B("old",G(R("subs"),R("formal"))),guard(compat(R("actual"),R("old")),R("p"),"generic parameter inferred inconsistently"),
             Once(Eq(R("old"),C("any")),B("subs",Put(R("subs"),R("formal"),R("actual")))),
             other=[B("subs",Put(R("subs"),R("formal"),R("actual")))]),
        End(OKS(R("subs")))),
   Once(Or(And(kind(R("formal"),"list"),kind(R("actual"),"list")),
           And(kind(R("formal"),"cell"),kind(R("actual"),"cell"))),
        B("k",G(Keys(R("formal")),C(0))),
        End(K("unify",formal=G(R("formal"),R("k")),actual=G(R("actual"),R("k")),vars=R("vars"),subs=R("subs"),p=R("p")))),
   Once(And(kind(R("formal"),"record"),kind(R("actual"),"record")),
        B("ff",G(R("formal"),"record")),B("aa",G(R("actual"),"record")),
        Once(Eq(Keys(R("ff")),Keys(R("aa"))),
             B("ks",Keys(R("ff"))),B("i",C(0)),
             Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
                  B("z",K("unify",formal=G(R("ff"),R("k")),actual=G(R("aa"),R("k")),vars=R("vars"),subs=R("subs"),p=R("p"))),prop("z"),
                  B("subs",G(R("z"),"subs")),inc()),
             End(OKS(R("subs"))))),
   B("z",K("substitute",t=R("formal"),subs=R("subs"),p=R("p"))),prop("z"),
   guard(compat(R("actual"),G(R("z"),"type")),R("p"),"argument type mismatch"),
   End(OKS(R("subs"))))

# Mechanical edits to exact compiler implementation call sites.
D["check.type"]["params"]["vars"]="any"
def patch_type_calls(x):
    if type(x) is dict:
        if x.get("op")=="call" and x.get("target")=="check.type":
            assert not any(a["port"]=="vars" for a in x["args"])
            x["args"].append({"port":"vars","value":R("vars")})
        for v in x.values():patch_type_calls(v)
    elif type(x) is list:
        for v in x:patch_type_calls(v)
# Type variable branch only within already validated declaration scope.
body=D["check.type"]["body"]
assert body[0]["cond"]==P("is_text",R("t"))
body[0]["body"].insert(0,Once(contains(R("vars"),R("t")),End(OK())))
patch_type_calls(body)

body=D["check.header"]["body"]
assert body[2]["cond"]==Has(R("f"),"type_params")
body[2:3]=[B("vars",K("vars",f=R("f"))),
           B("$vars_check",K("check_vars",vars=R("vars"),p=R("p"))),prop("$vars_check")]
patch_type_calls(body)

body=D["check.call_expr"]["body"]
# Only one edge loop contains the actual type compatibility guard.
loop=next(s for s in body if s["op"]=="activate" and s.get("mode")=="keep")
idx=next(i for i,s in enumerate(loop["body"]) if s["op"]=="activate" and
         any(y.get("op")=="end" and y.get("value",{}).get("fields",{}).get("error")==C("argument type mismatch") for y in s["body"]))
loop["body"][idx:idx+1]=[
    B("$generic_edge",K("unify",formal=G(R("ps"),R("k")),actual=G(R("z"),"type"),
                        vars=R("vars"),subs=R("subs"),p=R("q"))),prop("$generic_edge"),
    B("subs",G(R("$generic_edge"),"subs"))]
idx=next(i for i,s in enumerate(body) if s is loop)
body[idx:idx]=[B("vars",K("vars",f=R("meta"))),B("subs",K("empty"))]
idx=next(i for i,s in enumerate(body) if s.get("target")=="returns")
body[idx:idx+1]=[
    B("i",C(0)),Keep(Lt(R("i"),Len(R("vars"))),
                     B("v",G(R("vars"),R("i"))),guard(Has(R("subs"),R("v")),R("p"),"cannot infer generic parameter"),inc()),
    B("$generic_return",K("substitute",t=G(R("meta"),"returns"),subs=R("subs"),p=R("p"))),prop("$generic_return"),
    B("returns",G(R("$generic_return"),"type"))]

(HERE/"checker_generics.json").write_text(json.dumps({"schema":1,"entry":"check","defs":D},sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")
