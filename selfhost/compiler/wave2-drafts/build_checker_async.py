"""Independent authored checker draft: async/atomic/import effects.
Mechanical composition of compiler source, no input application semantics run in Python.
"""
import json,copy,string
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=copy.deepcopy(json.loads((HERE/"checker_sync.json").read_text())["defs"])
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
def Le(a,b):return P("le",a,b)
def Add(a,b):return P("add",a,b)
def Len(a):return P("len",a)
def Keys(a):return P("keys",a)
def Cat(a,b):return P("concat",a,C(b) if isinstance(b,str) else b)
def contains(xs,x):return K("contains",xs=xs,x=x)
def compat(a,b):return K("compatible",a=a,b=b)
def kind(t,k):return K("kind",x=t,k=C(k))
def prop(k):return Once(Not(G(R(k),"ok")),End(R(k)))
def guard(c,p,msg,code="E_TYPE"):return Once(Not(c),End(Rec(ok=C(False),code=C(code),path=p,error=C(msg))))
def ident(x):return And(P("is_text",x),Not(Eq(x,C(""))))
def inc(k="i"):return B(k,Add(R(k),C(1)))
def OK():return C({"ok":True})
def OKT(t):return Rec(ok=C(True),type=t,work=R("work"))
def OKB():return Rec(ok=C(True),env=R("env"),ended=C(False),work=R("work"))
def ev(k,x,p):return [B(k,K("expr",x=x,env=R("env"),defs=R("defs"),work=R("work"),p=p)),prop(k),B("work",G(R(k),"work"))]
def fields(x,req,opt,p):return K("fields",x=x,required=C(req),optional=C(opt),p=p)
def fn(n,ps,*body,ret="any"):D["check."+n]={"params":{k:"any" for k in ps},"returns":ret,"body":list(body)}
def fx(bit,unsafe=False,needs=C(False),has=C(False),p=R("p")):
    return [B("$fxnote",K("fx_note",work=R("work"),bit=C(bit),unsafe=C(unsafe),requires_atomic=needs,has_atomic=has,p=p)),prop("$fxnote"),B("work",G(R("$fxnote"),"work"))]
def fx_call(t,p=R("p"),spawn=False):return B("work",K("fx_edge",work=R("work"),target=t,spawn=C(spawn),p=p))
def envbind(k,t,p=R("p")):return [B("$eb",K("env_bind",env=R("env"),k=k,t=t,p=p)),prop("$eb"),B("env",G(R("$eb"),"env"))]

# Pinned source/ABI identities and reserved callback namespace.
fn("coordinate",["x"],
   Once(Not(ident(R("x"))),End(C(False))),
   Once(Not(Le(Len(R("x")),C(128))),End(C(False))),
   B("i",C(0)),Keep(Lt(R("i"),Len(R("x"))),B("c",P("slice",R("x"),R("i"),Add(R("i"),C(1)))),
       Once(Not(contains(C(list(string.ascii_letters+string.digits+"._-")),R("c"))),End(C(False))),inc()),End(C(True)),ret="bool")
fn("callback_event",["e"],End(And(Le(C(10),Len(R("e"))),Eq(P("slice",R("e"),C(0),C(10)),C("@callback/")))),ret="bool")
fn("foreign_type",["t"],
   Once(contains(C(["i64","bool","unit"]),R("t")),End(C(True))),
   Once(kind(R("t"),"resource"),End(K("coordinate",x=G(R("t"),"resource")))),
   Once(kind(R("t"),"list"),End(Eq(G(R("t"),"list"),C("i64")))),
   Once(kind(R("t"),"record"),
        B("r",G(R("t"),"record")),Once(Not(And(P("is_record",R("r")),Lt(C(0),Len(R("r"))))),End(C(False))),
        B("ks",Keys(R("r"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
             Once(Not(And(ident(R("k")),contains(C(["i64","bool"]),G(R("r"),R("k"))))),End(C(False))),inc()),End(C(True))),
   End(C(False)),ret="bool")
fn("imports",["imports","defs"],
   guard(P("is_record",R("imports")),C("$/imports"),"imports must be stable ID map","E_SCHEMA"),
   B("providers",K("empty")),B("ids",Keys(R("imports"))),B("i",C(0)),
   Keep(Lt(R("i"),Len(R("ids"))),B("id",G(R("ids"),R("i"))),B("p",K("field_path",p=C("$/imports"),k=R("id"))),
        guard(And(ident(R("id")),Not(Has(R("defs"),R("id")))),R("p"),"empty or colliding imported definition ID","E_REF"),
        B("f",G(R("imports"),R("id"))),B("z",fields(R("f"),["package","version","operation","abi","params","returns"],[],R("p"))),prop("z"),
        guard(And(K("coordinate",x=G(R("f"),"package")),And(K("coordinate",x=G(R("f"),"version")),K("coordinate",x=G(R("f"),"operation")))),R("p"),"invalid pinned capability coordinate","E_SCHEMA"),
        guard(Not(contains(C(["latest","head","stable"]),G(R("f"),"version"))),R("p"),"invalid pinned version","E_SCHEMA"),
        guard(Eq(G(R("f"),"abi"),C("bind-c-v1")),R("p"),"unsupported capability ABI","E_ABI"),
        B("ps",G(R("f"),"params")),guard(P("is_record",R("ps")),R("p"),"foreign parameter map required","E_SCHEMA"),
        B("ks",Keys(R("ps"))),B("j",C(0)),Keep(Lt(R("j"),Len(R("ks"))),B("k",G(R("ks"),R("j"))),
             B("t",G(R("ps"),R("k"))),guard(And(ident(R("k")),K("foreign_type",t=R("t"))),R("p"),"foreign parameter must use concrete supported ABI type"),
             B("z",K("meter.walk",x=R("t"),nlim=C(16384),blim=C(1048576),depth=C(0),p=R("p"))),prop("z"),inc("j")),
        B("t",G(R("f"),"returns")),guard(K("foreign_type",t=R("t")),R("p"),"foreign return must use concrete supported ABI type"),
        B("z",K("meter.walk",x=R("t"),nlim=C(16384),blim=C(1048576),depth=C(0),p=R("p"))),prop("z"),
        B("key",P("join_text",{"op":"list","items":[G(R("f"),"package"),G(R("f"),"version"),G(R("f"),"operation"),G(R("f"),"abi")]},C("|"))),
        B("signature",Rec(params=R("ps"),returns=R("t"))),
        Once(Has(R("providers"),R("key")),guard(Eq(G(R("providers"),R("key")),R("signature")),R("p"),"conflicting declarations of same capability","E_ABI"),
             other=[B("providers",Put(R("providers"),R("key"),R("signature")))]),inc()),
   End(OK()))
# Type rule expands activation and resource types, still no arbitrary pointers.
body=D["check.type"]["body"]
body[0]["body"].insert(1,Once(contains(C(["group","task","context"]),R("t")),End(OK())))
for i,s in enumerate(body):
    if s.get("op")=="activate" and s.get("cond",{}).get("target")=="check.kind" and any(a["value"]==C("resource") for a in s["cond"]["args"]):
        body[i]=Once(kind(R("t"),"resource"),guard(K("coordinate",x=G(R("t"),"resource")),R("p"),"invalid resource type"),End(OK()))
        break
else:raise RuntimeError("resource gate not found")
# Registry import declaration is source signature only, never an authorization.
body=D["check.with_budget"]["body"]
idx=next(i for i,s in enumerate(body) if s.get("op")=="activate" and s.get("cond")==Has(R("source"),"imports"))
body[idx:idx+1]=[B("imports",K("empty")),Once(Has(R("source"),"imports"),B("imports",G(R("source"),"imports")))]
idx=next(i for i,s in enumerate(body) if s.get("target")=="entry")
body[idx:idx]=[B("$imports_check",K("imports",imports=R("imports"),defs=R("defs"))),prop("$imports_check"),B("work",Put(R("work"),"imports",R("imports")))]
# Direct call of import uses exact stable declared ports; effect stays foreign.
body=D["check.call_expr"]["body"]
idx=next(i for i,s in enumerate(body) if s.get("target")=="target")+1
body[idx:idx]=[Once(And(ident(R("target")),Has(G(R("work"),"imports"),R("target"))),
    *fx(64,True),
    B("f",G(G(R("work"),"imports"),R("target"))),
    B("z",K("edges",args=G(R("x"),"args"),ps=G(R("f"),"params"),vars=C([]),partial=C(False),unknown=C(False),
            env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/args"))),prop("z"),B("work",G(R("z"),"work")),End(OKT(G(R("f"),"returns"))))]
body=D["check.closure_expr"]["body"]
idx=next(i for i,s in enumerate(body) if s.get("target")=="target")+1
body[idx:idx]=[guard(Not(And(ident(R("target")),Has(G(R("work"),"imports"),R("target")))),R("p"),"foreign import cannot be captured directly; use local checked wrapper","E_UNSUPPORTED")]
# A closure signature may carry a stable target; a declared foreign import
# cannot be smuggled through that target metadata either.
body=D["check.invoke_expr"]["body"]
site=next(x for x in body if x.get("op")=="activate" and x.get("cond")==Has(R("s"),"target"))
site["body"].insert(0,guard(Not(Has(G(R("work"),"imports"),G(R("s"),"target"))),R("p"),"foreign import only supports direct call","E_UNSUPPORTED"))
# Runtime primitive ABI exact signatures, explicit effect flags.
body=D["check.prim"]["body"]
sigs=next(s for s in body if s.get("target")=="sigs")["value"]["args"][0]["value"]["value"]
sigs.update({"group_new":{"params":["i64","i64"],"returns":"group"},"group_close":{"params":["group"],"returns":"bool"},
 "group_cancel":{"params":["group","task"],"returns":"bool"},"now":{"params":[],"returns":"i64"},
 "cell_read":{"params":["text"],"returns":"any"},"cell_write":{"params":["text","any"],"returns":"bool"}})
idx=next(i for i,s in enumerate(body) if s.get("target")=="signature")
body[idx:idx]=[
    Once(contains(C(["group_new","group_close","group_cancel"]),R("name")),*fx(2,True)),
    Once(Eq(R("name"),C("now")),*fx(4,True)),
    Once(Eq(R("name"),C("cell_read")),*fx(8)),
    Once(Eq(R("name"),C("cell_write")),*fx(16,False,needs=Not(G(R("work"),"atomic"))))]
# Statement validation shares exact type/resolution rules with ordinary expressions.
fn("activation_effect",["s","env","defs","ret","exits","work","p"],
   B("op",G(R("s"),"op")),
   Once(Eq(R("op"),C("emit")),B("z",fields(R("s"),["op","event","value"],["target"],R("p"))),prop("z"),*fx(2,True),
        B("event",G(R("s"),"event")),guard(ident(R("event")),R("p"),"invalid event identity","E_SCHEMA"),
        guard(Not(K("callback_event",e=R("event"))),R("p"),"callback-origin event cannot be emitted by a Bind graph","E_CAPABILITY"),
        *ev("z",G(R("s"),"value"),Cat(R("p"),"/value")),
        Once(Has(R("s"),"target"),*ev("z",G(R("s"),"target"),Cat(R("p"),"/target")),guard(compat(G(R("z"),"type"),C("context")),R("p"),"emit target must be context")),End(OKB())),
   Once(Eq(R("op"),C("wait")),B("z",fields(R("s"),["op","event","target"],["timeout"],R("p"))),prop("z"),*fx(2,True),
        B("event",G(R("s"),"event")),B("k",G(R("s"),"target")),
        guard(And(ident(R("event")),ident(R("k"))),R("p"),"invalid event or target identity","E_SCHEMA"),
        Once(K("callback_event",e=R("event")),guard(K("coordinate",x=P("slice",R("event"),C(10),Len(R("event")))),R("p"),"invalid callback stable identity","E_CAPABILITY")),
        Once(Has(R("s"),"timeout"),*ev("z",G(R("s"),"timeout"),Cat(R("p"),"/timeout")),guard(compat(G(R("z"),"type"),C("i64")),R("p"),"wait timeout must be i64")),
        *envbind(R("k"),C({"record":{"status":"text","value":"any"}})),End(OKB())),
   Once(Eq(R("op"),C("spawn")),B("z",fields(R("s"),["op","group","target","args"],["bind"],R("p"))),prop("z"),*fx(2,True),
        *ev("z",G(R("s"),"group"),Cat(R("p"),"/group")),guard(compat(G(R("z"),"type"),C("group")),R("p"),"spawn requires group"),
        B("target",G(R("s"),"target")),guard(Not(And(ident(R("target")),Has(G(R("work"),"imports"),R("target")))),R("p"),"foreign import cannot be spawned directly","E_UNSUPPORTED"),
        guard(And(ident(R("target")),Has(R("defs"),R("target"))),R("p"),"unknown spawn target","E_REF"),
        B("f",G(R("defs"),R("target"))),
        B("z",K("edges",args=G(R("s"),"args"),ps=G(R("f"),"params"),vars=K("vars",f=R("f")),partial=C(False),unknown=C(False),env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/args"))),prop("z"),B("work",G(R("z"),"work")),
        B("z",K("resolved_result",meta=R("f"),subs=G(R("z"),"subs"),partial=C(False),p=R("p"))),prop("z"),
        Once(Has(R("s"),"bind"),B("k",G(R("s"),"bind")),guard(ident(R("k")),R("p"),"invalid task binding","E_SCHEMA"),*envbind(R("k"),C("task"))),
        fx_call(R("target"),spawn=True),End(OKB())),
   Once(Eq(R("op"),C("join")),B("z",fields(R("s"),["op","group","target"],[],R("p"))),prop("z"),*fx(2,True),
        *ev("z",G(R("s"),"group"),Cat(R("p"),"/group")),guard(compat(G(R("z"),"type"),C("group")),R("p"),"join requires group"),
        B("k",G(R("s"),"target")),guard(ident(R("k")),R("p"),"invalid join binding","E_SCHEMA"),
        *envbind(R("k"),C({"list":"any"})),End(OKB())),
   Once(Eq(R("op"),C("atomic")),B("z",fields(R("s"),["op","body"],[],R("p"))),prop("z"),
        guard(Not(G(R("work"),"atomic")),R("p"),"nested atomic region unsupported","E_ATOMIC"),
        *fx(32,False,has=C(True)),B("work",Put(R("work"),"atomic",C(True))),
        B("z",K("block",body=G(R("s"),"body"),env=R("env"),defs=R("defs"),ret=R("ret"),exits=R("exits"),work=R("work"),p=Cat(R("p"),"/body"))),prop("z"),
        guard(Not(G(R("z"),"ended")),R("p"),"atomic region cannot end frame","E_ATOMIC"),
        B("env",G(R("z"),"env")),B("work",Put(G(R("z"),"work"),"atomic",C(False))),End(OKB())),
   End(Rec(ok=C(False),code=C("E_OP"),path=R("p"),error=C("unknown activation"))))
# Replace exact old unsupported activation fallback and add end-in-atomic guard.
matched=[0]
def patch_block(body):
    out=[]
    for stmt in body:
        stmt=copy.deepcopy(stmt)
        if stmt["op"]=="activate":
            # End branch local body includes a call to check.expr after exit
            # reason validation. Insert transaction prohibition before it.
            if stmt.get("cond")==Eq(R("op"),C("end")):
                idx=next(i for i,s in enumerate(stmt["body"]) if s.get("value",{}).get("target")=="check.expr")
                stmt["body"][idx:idx]=[guard(Not(G(R("work"),"atomic")),R("q"),"end cannot directly exit atomic retry region","E_ATOMIC")]
            stmt["body"]=patch_block(stmt["body"])
            if "else" in stmt:
                other=stmt["else"]
                if len(other)==2 and other[0].get("cond",{}).get("target")=="check.contains" and any(a["value"]==C(["emit","wait","spawn","join","atomic"]) for a in other[0]["cond"].get("args",[])):
                    stmt["else"]=[Once(contains(C(["emit","wait","spawn","join","atomic"]),R("op")),
                                       B("$activation",K("activation_effect",s=R("s"),env=R("env"),defs=R("defs"),ret=R("ret"),exits=R("exits"),work=R("work"),p=R("q"))),
                                       prop("$activation"),B("env",G(R("$activation"),"env")),B("work",G(R("$activation"),"work")),
                                       B("ended",Or(R("ended"),G(R("$activation"),"ended"))),other=[other[1]])]
                    matched[0]+=1
                else:stmt["else"]=patch_block(other)
        out.append(stmt)
    return out
D["check.block"]["body"]=patch_block(D["check.block"]["body"]);assert matched[0]==1,matched

(HERE/"checker_async.json").write_text(json.dumps({"schema":1,"entry":"check","defs":D},sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")
