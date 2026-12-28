"""Independent wave2 sync closures, cells, and effect-witness checker.
Mechanical wiring over authored compiler graphs only, never compilation input.
"""
import json,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent
D=copy.deepcopy(json.loads((HERE/"checker_generics.json").read_text())["defs"])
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
def ev(k,x,p):return [B(k,K("expr",x=x,env=R("env"),defs=R("defs"),work=R("work"),p=p)),prop(k),B("work",G(R(k),"work"))]
def fields(x,req,opt,p):return K("fields",x=x,required=C(req),optional=C(opt),p=p)
def fn(n,ps,*body):D["check."+n]={"params":{k:"any" for k in ps},"returns":"any","body":list(body)}
# Preserve derived compiler metadata while deducting resource counters.
def preserve(x):
    if type(x) is dict:
        for k,v in list(x.items()):
            if isinstance(v,dict) and v.get("op")=="record" and set(v.get("fields",{}))=={"nodes","bytes"}:
                f=v["fields"];x[k]=Put(Put(R("work"),"nodes",f["nodes"]),"bytes",f["bytes"])
            else:preserve(v)
    elif type(x) is list:
        for y in x:preserve(y)
for name in ("check.meter.consume_type","check.meter.entry"):preserve(D[name]["body"])
fn("fx_empty",[],End(C({"mask":0,"unsafe":False,"requires_atomic":False,"has_atomic":False,"calls":[],"spawns":[]})))
fn("mask_add",["mask","bit"],Once(Eq(P("mod",P("div",R("mask"),R("bit")),C(2)),C(0)),End(Add(R("mask"),R("bit")))),End(R("mask")))
fn("mask_union",["a","b"],B("bit",C(1)),Keep(Lt(R("bit"),C(512)),
    Once(Eq(P("mod",P("div",R("b"),R("bit")),C(2)),C(1)),B("a",K("mask_add",mask=R("a"),bit=R("bit")))),
    B("bit",P("mul",R("bit"),C(2)))),End(R("a")))
fn("fx_note",["work","bit","unsafe","requires_atomic","has_atomic","p"],
    guard(Not(And(G(R("work"),"atomic"),R("unsafe"))),R("p"),"operation not replay-safe inside atomic region","E_ATOMIC"),
    B("f",G(R("work"),"fx")),
    B("f",Put(R("f"),"mask",K("mask_add",mask=G(R("f"),"mask"),bit=R("bit")))),
    B("f",Put(R("f"),"unsafe",Or(G(R("f"),"unsafe"),R("unsafe")))),
    B("f",Put(R("f"),"requires_atomic",Or(G(R("f"),"requires_atomic"),R("requires_atomic")))),
    B("f",Put(R("f"),"has_atomic",Or(G(R("f"),"has_atomic"),R("has_atomic")))),
    End(Rec(ok=C(True),work=Put(R("work"),"fx",R("f")))))
fn("fx_edge",["work","target","spawn","p"],B("f",G(R("work"),"fx")),
    Once(R("spawn"),
        B("f",Put(R("f"),"spawns",P("append",G(R("f"),"spawns"),Rec(target=R("target"),path=R("p"))))),
        other=[B("f",Put(R("f"),"calls",P("append",G(R("f"),"calls"),Rec(target=R("target"),inside=G(R("work"),"atomic"),path=R("p")))))]),
    End(Put(R("work"),"fx",R("f"))))
def fx(bit,unsafe=False,needs=C(False),has=C(False),p=R("p")):
    return [B("$fxnote",K("fx_note",work=R("work"),bit=C(bit),unsafe=C(unsafe),requires_atomic=needs,has_atomic=has,p=p)),prop("$fxnote"),B("work",G(R("$fxnote"),"work"))]
def fx_call(t,p=R("p"),spawn=False):return B("work",K("fx_edge",work=R("work"),target=t,spawn=C(spawn),p=p))
# Exact cell and closure compatibility.
body=D["check.compatible"]["body"];end=body.pop()
body.extend([
    Once(And(kind(R("a"),"cell"),kind(R("b"),"cell")),
         End(Or(Eq(G(R("a"),"cell"),G(R("b"),"cell")),Or(Eq(G(R("a"),"cell"),C("any")),Eq(G(R("b"),"cell"),C("any")))))),
    Once(And(kind(R("a"),"closure"),kind(R("b"),"closure")),
         B("aa",G(R("a"),"closure")),B("bb",G(R("b"),"closure")),
         Once(And(And(Has(R("aa"),"target"),Has(R("bb"),"target")),Not(Eq(G(R("aa"),"target"),G(R("bb"),"target")))),End(C(False))),
         End(And(Eq(G(R("aa"),"params"),G(R("bb"),"params")),compat(G(R("aa"),"returns"),G(R("bb"),"returns"))))),end])
body=D["check.type"]["body"]
body[-2:]=[
    Once(kind(R("t"),"cell"),End(K("type",t=G(R("t"),"cell"),p=R("p"),vars=R("vars")))),
    Once(kind(R("t"),"closure"),
         B("s",G(R("t"),"closure")),B("z",fields(R("s"),["params","returns"],["target","type_params"],R("p"))),prop("z"),
         Once(Has(R("s"),"target"),guard(ident(G(R("s"),"target")),R("p"),"invalid closure target")),
         B("more",K("vars",f=R("s"))),B("z",K("check_vars",vars=R("more"),p=R("p"))),prop("z"),
         B("vs",R("vars")),B("i",C(0)),Keep(Lt(R("i"),Len(R("more"))),B("vs",P("append",R("vs"),G(R("more"),R("i")))),inc()),
         B("ps",G(R("s"),"params")),guard(P("is_record",R("ps")),R("p"),"closure parameter map required"),
         B("ks",Keys(R("ps"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
             guard(ident(R("k")),R("p"),"empty closure parameter ID"),
             B("z",K("type",t=G(R("ps"),R("k")),p=R("p"),vars=R("vs"))),prop("z"),inc()),
         End(K("type",t=G(R("s"),"returns"),p=R("p"),vars=R("vs")))),
    Once(kind(R("t"),"resource"),End(Rec(ok=C(False),code=C("E_UNSUPPORTED"),path=R("p"),error=C("resource outside sync checker draft")))),
    End(Rec(ok=C(False),code=C("E_TYPE"),path=R("p"),error=C("invalid type descriptor")))]
# Shared explicit port-checking helper for direct calls and partial captures.
fn("edges",["args","ps","vars","partial","unknown","env","defs","work","p"],
   guard(P("is_list",R("args")),R("p"),"inputs must be ordered port/value edges","E_SCHEMA"),
   B("seen",K("empty")),B("subs",K("empty")),B("i",C(0)),
   Keep(Lt(R("i"),Len(R("args"))),
        B("edge",G(R("args"),R("i"))),B("q",Cat(Cat(R("p"),"/"),P("i64_text",R("i")))),
        B("z",fields(R("edge"),["port","value"],[],R("q"))),prop("z"),
        B("k",G(R("edge"),"port")),guard(ident(R("k")),R("q"),"invalid stable input port","E_PORT"),
        Once(Not(R("unknown")),guard(Has(R("ps"),R("k")),R("q"),"unknown input port","E_PORT")),
        guard(Not(Has(R("seen"),R("k"))),R("q"),"duplicate input port","E_PORT"),
        B("seen",Put(R("seen"),R("k"),C(True))),*ev("z",G(R("edge"),"value"),Cat(R("q"),"/value")),
        Once(Not(R("unknown")),B("z",K("unify",formal=G(R("ps"),R("k")),actual=G(R("z"),"type"),vars=R("vars"),subs=R("subs"),p=R("q"))),
             prop("z"),B("subs",G(R("z"),"subs"))),inc()),
   Once(And(Not(R("partial")),Not(R("unknown"))),guard(Eq(Len(R("seen")),Len(R("ps"))),R("p"),"missing stable input port(s)","E_PORT")),
   End(Rec(ok=C(True),seen=R("seen"),subs=R("subs"),work=R("work"))))
fn("resolved_result",["meta","subs","partial","p"],B("vars",K("vars",f=R("meta"))),
   Once(Not(R("partial")),B("i",C(0)),Keep(Lt(R("i"),Len(R("vars"))),B("v",G(R("vars"),R("i"))),guard(Has(R("subs"),R("v")),R("p"),"cannot infer generic parameter"),inc())),
   B("z",K("substitute",t=G(R("meta"),"returns"),subs=R("subs"),p=R("p"))),prop("z"),B("t",G(R("z"),"type")),
   Once(Not(Eq(K("exits",f=R("meta")),C(["value"]))),B("t",Rec(record=Rec(reason=C("text"),value=R("t"))))),
   End(Rec(ok=C(True),type=R("t"))))
fn("call_expr",["x","env","defs","p","work"],
   B("z",fields(R("x"),["op","target","args"],[],R("p"))),prop("z"),
   B("target",G(R("x"),"target")),guard(And(ident(R("target")),Has(R("defs"),R("target"))),R("p"),"unknown definition","E_REF"),
   B("meta",G(R("defs"),R("target"))),
   B("z",K("edges",args=G(R("x"),"args"),ps=G(R("meta"),"params"),vars=K("vars",f=R("meta")),partial=C(False),unknown=C(False),env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/args"))),prop("z"),B("work",G(R("z"),"work")),
   B("z",K("resolved_result",meta=R("meta"),subs=G(R("z"),"subs"),partial=C(False),p=R("p"))),prop("z"),
   fx_call(R("target")),End(OKT(G(R("z"),"type"))))
fn("closure_expr",["x","env","defs","p","work"],
   B("z",fields(R("x"),["op","target","captures"],[],R("p"))),prop("z"),
   B("target",G(R("x"),"target")),guard(And(ident(R("target")),Has(R("defs"),R("target"))),R("p"),"unknown closure definition","E_REF"),
   B("meta",G(R("defs"),R("target"))),B("ps",G(R("meta"),"params")),B("vars",K("vars",f=R("meta"))),
   B("z",K("edges",args=G(R("x"),"captures"),ps=R("ps"),vars=R("vars"),partial=C(True),unknown=C(False),env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/captures"))),prop("z"),
   B("work",G(R("z"),"work")),B("seen",G(R("z"),"seen")),B("subs",G(R("z"),"subs")),
   B("z",K("resolved_result",meta=R("meta"),subs=R("subs"),partial=C(True),p=R("p"))),prop("z"),B("t",G(R("z"),"type")),*fx(1,True),
   B("remaining",K("empty")),B("ks",Keys(R("ps"))),B("i",C(0)),B("$rb",C({"nodes":16384,"bytes":1048576})),
   Keep(Lt(R("i"),Len(R("ks"))),B("k",G(R("ks"),R("i"))),
        Once(Not(Has(R("seen"),R("k"))),B("z",K("substitute",t=G(R("ps"),R("k")),subs=R("subs"),p=R("p"))),prop("z"),
             B("$c",K("meter.entry",key=R("k"),t=G(R("z"),"type"),work=R("$rb"),p=R("p"))),prop("$c"),B("$rb",G(R("$c"),"work")),
             B("remaining",Put(R("remaining"),R("k"),G(R("z"),"type")))),inc()),
   B("free",C([])),B("i",C(0)),Keep(Lt(R("i"),Len(R("vars"))),B("v",G(R("vars"),R("i"))),
        Once(Not(Has(R("subs"),R("v"))),B("free",P("append",R("free"),R("v")))),inc()),
   End(OKT(Rec(closure=Rec(target=R("target"),params=R("remaining"),returns=R("t"),type_params=R("free"))))))
fn("invoke_expr",["x","env","defs","p","work"],
   B("z",fields(R("x"),["op","value","args"],[],R("p"))),prop("z"),*fx(128,True),
   *ev("z",G(R("x"),"value"),Cat(R("p"),"/value")),B("t",G(R("z"),"type")),
   Once(Eq(R("t"),C("any")),
        B("z",K("edges",args=G(R("x"),"args"),ps=C({}),vars=C([]),partial=C(False),unknown=C(True),env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/args"))),prop("z"),
        B("work",G(R("z"),"work")),End(OKT(C("any")))),
   guard(kind(R("t"),"closure"),R("p"),"invoke requires callable value"),
   B("s",G(R("t"),"closure")),B("vars",K("vars",f=R("s"))),
   B("z",K("edges",args=G(R("x"),"args"),ps=G(R("s"),"params"),vars=R("vars"),partial=C(False),unknown=C(False),env=R("env"),defs=R("defs"),work=R("work"),p=Cat(R("p"),"/args"))),prop("z"),
   B("work",G(R("z"),"work")),B("subs",G(R("z"),"subs")),
   B("i",C(0)),Keep(Lt(R("i"),Len(R("vars"))),B("v",G(R("vars"),R("i"))),guard(Has(R("subs"),R("v")),R("p"),"cannot infer closure type parameter"),inc()),
   B("z",K("substitute",t=G(R("s"),"returns"),subs=R("subs"),p=R("p"))),prop("z"),
   Once(Has(R("s"),"target"),guard(Has(R("defs"),G(R("s"),"target")),R("p"),"unknown closure target","E_REF"),fx_call(G(R("s"),"target"))),
   End(OKT(G(R("z"),"type"))))
body=D["check.expr_raw"]["body"]
idx=next(i for i,s in enumerate(body) if s.get("op")=="activate" and s.get("cond",{}).get("target")=="check.contains" and
         any(a["value"]==C(["closure","invoke"]) for a in s["cond"].get("args",[])))
body[idx:idx+1]=[Once(Eq(R("op"),C("closure")),End(K("closure_expr",x=R("x"),env=R("env"),defs=R("defs"),work=R("work"),p=R("p")))),
                 Once(Eq(R("op"),C("invoke")),End(K("invoke_expr",x=R("x"),env=R("env"),defs=R("defs"),work=R("work"),p=R("p"))))]
body=D["check.prim"]["body"]
sigs=next(s for s in body if s.get("target")=="sigs")["value"]["args"][0]["value"]["value"]
sigs.update({"alloc":{"params":["any"],"returns":{"cell":"any"}},"read":{"params":[{"cell":"any"}],"returns":"any"},"write":{"params":[{"cell":"any"},"any"],"returns":"bool"},"context_id":{"params":[],"returns":"context"}})
idx=next(i for i,s in enumerate(body) if s.get("target")=="signature")
body[idx:idx]=[Once(contains(C(["alloc","read","write"]),R("name")),*fx(1,True)),Once(Eq(R("name"),C("context_id")),*fx(256))]
body[-1:-1]=[
    Once(Eq(R("name"),C("alloc")),B("result",Rec(cell=G(R("types"),C(0))))),
    Once(Eq(R("name"),C("read")),B("col",G(R("types"),C(0))),Once(kind(R("col"),"cell"),B("result",G(R("col"),"cell")))),
    Once(Eq(R("name"),C("write")),B("col",G(R("types"),C(0))),Once(kind(R("col"),"cell"),guard(compat(G(R("types"),C(1)),G(R("col"),"cell")),R("p"),"cell write type mismatch")))]
D["check.type"]["body"][0]["body"].insert(1,Once(Eq(R("t"),C("context")),End(OK())))

# Monotonic propagation across actual direct local call edges. Reverse
# worklist. Spawn and atomic checks are already present for next draft.
fn("propagate",["infos","entry","p"],
   B("incoming",K("empty")),B("queue",C([])),B("queued",K("empty")),B("ids",Keys(R("infos"))),B("i",C(0)),
   Keep(Lt(R("i"),Len(R("ids"))),B("id",G(R("ids"),R("i"))),B("f",G(R("infos"),R("id"))),
        B("cs",G(R("f"),"calls")),B("j",C(0)),Keep(Lt(R("j"),Len(R("cs"))),B("edge",G(R("cs"),R("j"))),B("target",G(R("edge"),"target")),
             B("xs",C([])),Once(Has(R("incoming"),R("target")),B("xs",G(R("incoming"),R("target")))),
             B("xs",P("append",R("xs"),Rec(caller=R("id"),inside=G(R("edge"),"inside")))),
             B("incoming",Put(R("incoming"),R("target"),R("xs"))),inc("j")),
        Once(Or(Not(Eq(G(R("f"),"mask"),C(0))),Or(G(R("f"),"unsafe"),Or(G(R("f"),"requires_atomic"),G(R("f"),"has_atomic")))),
             B("queue",P("append",R("queue"),R("id"))),B("queued",Put(R("queued"),R("id"),C(True)))),inc()),
   B("i",C(0)),Keep(Lt(R("i"),Len(R("queue"))),B("id",G(R("queue"),R("i"))),B("queued",P("drop_key",R("queued"),R("id"))),
        B("callee",G(R("infos"),R("id"))),
        Once(Has(R("incoming"),R("id")),B("xs",G(R("incoming"),R("id"))),B("j",C(0)),
             Keep(Lt(R("j"),Len(R("xs"))),B("edge",G(R("xs"),R("j"))),B("caller",G(R("edge"),"caller")),B("old",G(R("infos"),R("caller"))),B("f",R("old")),
                  B("f",Put(R("f"),"mask",K("mask_union",a=G(R("f"),"mask"),b=G(R("callee"),"mask")))),
                  B("f",Put(R("f"),"unsafe",Or(G(R("f"),"unsafe"),G(R("callee"),"unsafe")))),
                  B("f",Put(R("f"),"has_atomic",Or(G(R("f"),"has_atomic"),G(R("callee"),"has_atomic")))),
                  B("f",Put(R("f"),"requires_atomic",Or(G(R("f"),"requires_atomic"),And(Not(G(R("edge"),"inside")),G(R("callee"),"requires_atomic"))))),
                  Once(Not(Eq(R("f"),R("old"))),B("infos",Put(R("infos"),R("caller"),R("f"))),
                       Once(Not(Has(R("queued"),R("caller"))),B("queue",P("append",R("queue"),R("caller"))),B("queued",Put(R("queued"),R("caller"),C(True))))),inc("j"))),inc()),
   B("out",K("empty")),B("i",C(0)),Keep(Lt(R("i"),Len(R("ids"))),B("id",G(R("ids"),R("i"))),B("f",G(R("infos"),R("id"))),
        B("cs",G(R("f"),"calls")),B("j",C(0)),Keep(Lt(R("j"),Len(R("cs"))),B("edge",G(R("cs"),R("j"))),
             Once(G(R("edge"),"inside"),B("callee",G(R("infos"),G(R("edge"),"target"))),
                  guard(Not(Or(G(R("callee"),"unsafe"),G(R("callee"),"has_atomic"))),G(R("edge"),"path"),"transitive call cannot run within atomic retry region","E_ATOMIC")),inc("j")),
        B("ss",G(R("f"),"spawns")),B("j",C(0)),Keep(Lt(R("j"),Len(R("ss"))),B("edge",G(R("ss"),R("j"))),
             guard(Not(G(G(R("infos"),G(R("edge"),"target")),"requires_atomic")),G(R("edge"),"path"),"spawned target requires atomic caller","E_ATOMIC"),inc("j")),
        B("out",Put(R("out"),R("id"),Rec(effect_mask=G(R("f"),"mask"),requires_atomic=G(R("f"),"requires_atomic")))),inc()),
   guard(Not(G(G(R("infos"),R("entry")),"requires_atomic")),C("$/entry"),"entry requires atomic caller","E_ATOMIC"),
   End(Rec(ok=C(True),effects=R("out"))))
body=D["check.with_budget"]["body"]
loops=[s for s in body if s["op"]=="activate" and s.get("mode")=="keep"];assert len(loops)==2
loop=loops[-1];idx=body.index(loop);body[idx:idx]=[B("infos",K("empty"))]
idx=next(i for i,s in enumerate(loop["body"]) if s.get("value",{}).get("target")=="check.block")
loop["body"][idx:idx]=[B("work",Put(Put(R("work"),"fx",K("fx_empty")),"atomic",C(False)))]
loop["body"].insert(len(loop["body"])-1,B("infos",Put(R("infos"),R("k"),G(R("work"),"fx"))))
assert body[-1]==End(OK())
body[-1]=End(K("propagate",infos=R("infos"),entry=R("entry"),p=C("$")))

(HERE/"checker_sync.json").write_text(json.dumps({"schema":1,"entry":"check","defs":D},sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n")
