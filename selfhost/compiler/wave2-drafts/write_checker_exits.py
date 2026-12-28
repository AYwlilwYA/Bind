"""Wave2 independent multi-exit checker draft (not integrated/frozen wave1).

Every validation, iteration, inference and diagnostic below is emitted as
Bind graph operations. This script never reads or evaluates compilation input.
The canonical artifact is checker.json; Python is only a readable graph writer.
"""
import json
from pathlib import Path
D={}
def C(x):return {"op":"const","value":x}
def R(k):return {"op":"ref","id":k}
def P(n,*xs):return {"op":"prim","name":n,"args":list(xs)}
def K(n,**xs):return {"op":"call","target":n,"args":[{"port":k,"value":v} for k,v in xs.items()]}
def H(n,**xs):return K("check."+n,**xs)
def B(k,x):return {"op":"bind","target":k,"value":x}
def End(x):return {"op":"end","value":x}
def Once(c,*body,other=None):
    return {"op":"activate","mode":"once","cond":c,"body":list(body),**({"else":other} if other is not None else {})}
def Keep(c,*body):return {"op":"activate","mode":"keep","cond":c,"body":list(body)}
def Rec(**xs):return {"op":"record","fields":xs}
def G(x,k):return P("get",x,C(k) if isinstance(k,str) else k)
def Has(x,k):return P("has",x,C(k) if isinstance(k,str) else k)
def Put(x,k,v):return P("put",x,C(k) if isinstance(k,str) else k,v)
def Eq(a,b):return P("eq",a,b)
def Not(a):return P("not",a)
def And(a,b):return P("and",a,b)
def Or(a,b):return P("or",a,b)
def Len(a):return P("len",a)
def Lt(a,b):return P("lt",a,b)
def Add(a,b):return P("add",a,b)
def Cat(a,b):return P("concat",a,C(b) if isinstance(b,str) else b)
def At(x,i):return P("get",x,i)
def Keys(x):return P("keys",x)
def Num(i):return P("i64_text",i)
def J(x):return P("json_text",x)
def isrec(x):return P("is_record",x)
def islist(x):return P("is_list",x)
def istext(x):return P("is_text",x)
def isunit(x):return P("is_unit",x)
def ident(x):return And(istext(x),Not(Eq(x,C(""))))
def kind(x,k):return H("kind",x=x,k=C(k))
def inc(k="i"):return B(k,Add(R(k),C(1)))
def OK():return C({"ok":True})
def OKT(t):return Rec(ok=C(True),type=t)
def ERR(code,p,msg):return Rec(ok=C(False),code=C(code),path=p,error=C(msg) if isinstance(msg,str) else msg)
def guard(cond,code,p,msg):return Once(Not(cond),End(ERR(code,p,msg)))
def prop(k):return Once(Not(G(R(k),"ok")),End(R(k)))
def typ(x,p):return H("type",t=x,p=p)
def expr(x,p):return H("expr",x=x,env=R("env"),defs=R("defs"),p=p)
def block(x,env,p):return H("block",body=x,env=env,defs=R("defs"),ret=R("ret"),exits=R("exits"),p=p)
def compat(a,b):return H("compatible",a=a,b=b)
def merge(a,b):return H("merge",a=a,b=b)
def contains(xs,x):return H("contains",xs=xs,x=x)
def fields(x,req,opt,p):return H("fields",x=x,required=C(req),optional=C(opt),p=p)
def fn(n,ps,*body,ret="any"):
    D["check."+n if n!="check" else n]={"params":{k:"any" for k in ps},"returns":ret,"body":list(body)}

# Basic implementation-local helpers. No host "type-check" primitive.
fn("identity",["x"],End(R("x")))
fn("empty",[],End(C({})))
fn("contains",["xs","x"],
    B("i",C(0)),Keep(Lt(R("i"),Len(R("xs"))),
        Once(Eq(At(R("xs"),R("i")),R("x")),End(C(True))),inc()),
    End(C(False)),ret="bool")
fn("kind",["x","k"],End(And(isrec(R("x")),And(Eq(Len(R("x")),C(1)),Has(R("x"),R("k"))))),ret="bool")
fn("segment",["x"],
    B("i",C(0)),B("out",C("")),
    Keep(And(Lt(R("i"),Len(R("x"))),Lt(R("i"),C(1024))),
        B("c",P("slice",R("x"),R("i"),Add(R("i"),C(1)))),
        Once(Eq(R("c"),C("~")),B("out",Cat(R("out"),"~0")),
             other=[Once(Eq(R("c"),C("/")),B("out",Cat(R("out"),"~1")),other=[B("out",Cat(R("out"),R("c")))])]),inc()),
    End(R("out")),ret="text")
fn("field_path",["p","k"],End(Cat(Cat(R("p"),"/"),H("segment",x=R("k")))),ret="text")
fn("fields",["x","required","optional","p"],
    guard(isrec(R("x")),"E_SCHEMA",R("p"),"expected object"),
    B("i",C(0)),Keep(Lt(R("i"),Len(R("required"))),
        B("k",At(R("required"),R("i"))),
        guard(Has(R("x"),R("k")),"E_SCHEMA",R("p"),Cat(C("missing field: "),R("k"))),inc()),
    B("ks",Keys(R("x"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),
        B("k",At(R("ks"),R("i"))),
        guard(Or(contains(R("required"),R("k")),contains(R("optional"),R("k"))),
              "E_SCHEMA",R("p"),Cat(C("extra field: "),R("k"))),inc()),End(OK()))
fn("compatible",["a","b"],
    Once(Or(Eq(R("a"),R("b")),Or(Eq(R("a"),C("any")),Eq(R("b"),C("any")))),End(C(True))),
    Once(And(kind(R("a"),"list"),kind(R("b"),"list")),
         End(compat(G(R("a"),"list"),G(R("b"),"list")))),
    Once(And(kind(R("a"),"record"),kind(R("b"),"record")),
         B("aa",G(R("a"),"record")),B("bb",G(R("b"),"record")),
         Once(Not(Eq(Keys(R("aa")),Keys(R("bb")))),End(C(False))),
         B("ks",Keys(R("aa"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),
            B("k",At(R("ks"),R("i"))),
            Once(Not(compat(G(R("aa"),R("k")),G(R("bb"),R("k")))),End(C(False))),inc()),
         End(C(True))),
    End(C(False)),ret="bool")
fn("merge",["a","b"],
    Once(Eq(R("a"),R("b")),End(R("a"))),
    Once(And(kind(R("a"),"list"),kind(R("b"),"list")),
         End(Rec(list=merge(G(R("a"),"list"),G(R("b"),"list"))))),
    Once(And(kind(R("a"),"record"),kind(R("b"),"record")),
         B("aa",G(R("a"),"record")),B("bb",G(R("b"),"record")),
         Once(Eq(Keys(R("aa")),Keys(R("bb"))),
              B("out",H("empty")),B("ks",Keys(R("aa"))),B("i",C(0)),
              Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),
                   B("out",Put(R("out"),R("k"),merge(G(R("aa"),R("k")),G(R("bb"),R("k"))))),inc()),
              End(Rec(record=R("out"))))),
    End(C("any")))
fn("join_env",["a","b"],
    B("out",H("empty")),B("ks",Keys(R("a"))),B("i",C(0)),
    Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),
         Once(Has(R("b"),R("k")),B("out",Put(R("out"),R("k"),merge(G(R("a"),R("k")),G(R("b"),R("k")))))),
         inc()),End(R("out")))
fn("env_bind",["env","k","t","p"],
    Once(Has(R("env"),R("k")),
         B("old",G(R("env"),R("k"))),
         guard(compat(R("t"),R("old")),"E_TYPE",R("p"),"binding changed inferred type"),
         Once(Eq(R("t"),C("any")),End(Rec(ok=C(True),env=R("env"))))),
    End(Rec(ok=C(True),env=Put(R("env"),R("k"),R("t")))))

# Types are authored once in graph signatures. No inference from names.
fn("type",["t","p"],
    Once(istext(R("t")),
         Once(contains(C(["any","i64","bool","text","unit"]),R("t")),End(OK())),
         Once(contains(C(["group","task","context"]),R("t")),End(ERR("E_UNSUPPORTED",R("p"),"activation type outside stage2 wave1"))),
         End(ERR("E_TYPE",R("p"),"invalid type"))),
    guard(isrec(R("t")),"E_TYPE",R("p"),"invalid type descriptor"),
    Once(kind(R("t"),"list"),End(typ(G(R("t"),"list"),R("p")))),
    Once(kind(R("t"),"record"),
         B("r",G(R("t"),"record")),guard(isrec(R("r")),"E_TYPE",R("p"),"record type fields must be map"),
         B("ks",Keys(R("r"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),
            B("k",At(R("ks"),R("i"))),guard(Not(Eq(R("k"),C(""))),"E_TYPE",R("p"),"empty field identity"),
            B("z",typ(G(R("r"),R("k")),R("p"))),prop("z"),inc()),End(OK())),
    Once(Or(kind(R("t"),"cell"),Or(kind(R("t"),"resource"),kind(R("t"),"closure"))),
         End(ERR("E_UNSUPPORTED",R("p"),"type outside stage2 wave1"))),
    End(ERR("E_TYPE",R("p"),"invalid type descriptor")))
fn("literal",["v","p"],
    Once(isunit(R("v")),End(OKT(C("unit")))),
    Once(P("is_bool",R("v")),End(OKT(C("bool")))),
    Once(P("is_i64",R("v")),End(OKT(C("i64")))),
    Once(istext(R("v")),End(OKT(C("text")))),
    Once(islist(R("v")),
         B("t",H("identity",x=C("any"))),B("i",C(0)),
         Keep(Lt(R("i"),Len(R("v"))),B("z",H("literal",v=At(R("v"),R("i")),p=R("p"))),prop("z"),
              Once(Eq(R("i"),C(0)),B("t",G(R("z"),"type")),other=[B("t",merge(R("t"),G(R("z"),"type")))]),inc()),
         End(OKT(Rec(list=R("t"))))),
    Once(isrec(R("v")),
         B("out",H("empty")),B("ks",Keys(R("v"))),B("i",C(0)),
         Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),
              guard(Not(Eq(R("k"),C(""))),"E_TYPE",R("p"),"empty record field"),
              B("z",H("literal",v=G(R("v"),R("k")),p=R("p"))),prop("z"),
              B("out",Put(R("out"),R("k"),G(R("z"),"type"))),inc()),
         End(OKT(Rec(record=R("out"))))),
    End(ERR("E_TYPE",R("p"),"unsupported literal type")))

# Primitive signatures. This is an authored language rule table in a Bind
# constant, not a host evaluation of an input expression.
SIG={}
def sig(n,ps,r):SIG[n]={"params":ps,"returns":r}
for n in ("add","sub","mul","div","mod","int_add"):sig(n,["i64","i64"],"i64")
for n in ("lt","le","gt","ge","less"):sig(n,["i64","i64"],"bool")
for n in ("eq","ne"):sig(n,["any","any"],"bool")
for n in ("and","or"):sig(n,["bool","bool"],"bool")
sig("not",["bool"],"bool");sig("select",["bool","any","any"],"any")
sig("len",["any"],"i64");sig("get",["any","any"],"any")
sig("append",[{"list":"any"},"any"],{"list":"any"})
sig("remove",[{"list":"any"},"i64"],{"list":"any"})
sig("concat",["text","text"],"text")
for n in ("is_list","is_record","is_i64","is_bool","is_text","is_unit","is_ref"):sig(n,["any"],"bool")
sig("keys",["any"],{"list":"text"});sig("has",["any","text"],"bool")
sig("put",["any","any","any"],"any");sig("drop_key",["any","text"],"any")
sig("slice",["any","i64","i64"],"any")
sig("i64_text",["i64"],"text");sig("text_i64",["text"],"i64")
sig("text_bytes",["text"],{"list":"i64"});sig("bytes_text",[{"list":"i64"}],"text")
sig("json_text",["any"],"text");sig("text_json",["text"],"any");sig("join_text",[{"list":"text"},"text"],"text")
fn("prim",["x","env","defs","p"],
    B("f",fields(R("x"),["op","name","args"],[],R("p"))),prop("f"),
    B("name",G(R("x"),"name")),guard(ident(R("name")),"E_SCHEMA",R("p"),"invalid primitive identity"),
    B("sigs",H("identity",x=C(SIG))),
    Once(Not(Has(R("sigs"),R("name"))),
         Once(contains(C(["alloc","read","write","context_id","group_new","group_close","group_cancel","now","cell_read","cell_write"]),R("name")),
              End(ERR("E_UNSUPPORTED",R("p"),"effect primitive outside stage2 wave1"))),
         End(ERR("E_REF",R("p"),Cat(C("unknown primitive: "),R("name"))))),
    B("signature",G(R("sigs"),R("name"))),B("params",G(R("signature"),"params")),
    B("args",G(R("x"),"args")),guard(islist(R("args")),"E_SCHEMA",R("p"),"primitive arguments must be array"),
    guard(Eq(Len(R("args")),Len(R("params"))),"E_PORT",R("p"),"primitive arity mismatch"),
    B("types",H("identity",x=C([]))),B("i",C(0)),
    Keep(Lt(R("i"),Len(R("args"))),
         B("z",expr(At(R("args"),R("i")),Cat(Cat(R("p"),"/args/"),Num(R("i"))))),prop("z"),
         B("t",G(R("z"),"type")),
         guard(compat(R("t"),At(R("params"),R("i"))),"E_TYPE",R("p"),"primitive parameter type mismatch"),
         B("types",P("append",R("types"),R("t"))),inc()),
    B("result",G(R("signature"),"returns")),
    Once(contains(C(["eq","ne"]),R("name")),
         guard(compat(At(R("types"),C(0)),At(R("types"),C(1))),"E_TYPE",R("p"),"incompatible comparison")),
    Once(Eq(R("name"),C("select")),B("result",merge(At(R("types"),C(1)),At(R("types"),C(2))))),
    Once(Eq(R("name"),C("len")),
         B("col",At(R("types"),C(0))),
         guard(Or(Eq(R("col"),C("any")),Or(Eq(R("col"),C("text")),Or(kind(R("col"),"list"),kind(R("col"),"record")))),
               "E_TYPE",R("p"),"len requires sequence or record")),
    Once(Eq(R("name"),C("get")),
         B("col",At(R("types"),C(0))),B("idx",At(R("types"),C(1))),
         Once(kind(R("col"),"list"),
              guard(compat(R("idx"),C("i64")),"E_TYPE",R("p"),"list index must be i64"),
              B("result",G(R("col"),"list")),
              other=[Once(kind(R("col"),"record"),
                           guard(compat(R("idx"),C("text")),"E_TYPE",R("p"),"record key must be text"),
                           B("keyexpr",At(R("args"),C(1))),
                           Once(Eq(G(R("keyexpr"),"op"),C("const")),
                                B("key",G(R("keyexpr"),"value")),
                                guard(And(istext(R("key")),Has(G(R("col"),"record"),R("key"))),"E_REF",R("p"),"unknown record field"),
                                B("result",G(G(R("col"),"record"),R("key")))),
                           other=[guard(Eq(R("col"),C("any")),"E_TYPE",R("p"),"get expects list/record")])])),
    Once(Eq(R("name"),C("append")),
         B("col",At(R("types"),C(0))),
         Once(kind(R("col"),"list"),
              guard(compat(At(R("types"),C(1)),G(R("col"),"list")),"E_TYPE",R("p"),"list item type mismatch"),
              B("result",Rec(list=merge(G(R("col"),"list"),At(R("types"),C(1))))))),
    Once(Eq(R("name"),C("remove")),B("result",At(R("types"),C(0)))),
    Once(contains(C(["keys","has","drop_key"]),R("name")),
         B("col",At(R("types"),C(0))),
         guard(Or(Eq(R("col"),C("any")),kind(R("col"),"record")),"E_TYPE",R("p"),"record primitive requires record")),
    Once(Eq(R("name"),C("put")),
         B("col",At(R("types"),C(0))),
         guard(Or(Eq(R("col"),C("any")),Or(kind(R("col"),"record"),kind(R("col"),"list"))),"E_TYPE",R("p"),"put requires record/list"),
         Once(kind(R("col"),"record"),
              guard(compat(At(R("types"),C(1)),C("text")),"E_TYPE",R("p"),"record key must be text")),
         Once(kind(R("col"),"list"),
              guard(compat(At(R("types"),C(1)),C("i64")),"E_TYPE",R("p"),"list index must be i64"),
              guard(compat(At(R("types"),C(2)),G(R("col"),"list")),"E_TYPE",R("p"),"list item type mismatch"),
              B("result",R("col")))),
    Once(Eq(R("name"),C("slice")),
         B("col",At(R("types"),C(0))),
         guard(Or(Eq(R("col"),C("any")),Or(Eq(R("col"),C("text")),kind(R("col"),"list"))),"E_TYPE",R("p"),"slice requires text/list"),
         B("result",R("col"))),
    End(OKT(R("result"))))

# Multi-exit semantics: raw end payload is separately checked; callers see
# reason/value wrapper for every signature except exactly ["value"].
fn("exits",["f"],
    Once(Has(R("f"),"exits"),End(G(R("f"),"exits"))),End(C(["value"])))
fn("call_expr",["x","env","defs","p"],
    B("f",fields(R("x"),["op","target","args"],[],R("p"))),prop("f"),
    B("target",G(R("x"),"target")),
    guard(And(ident(R("target")),Has(R("defs"),R("target"))),"E_REF",R("p"),"unknown definition"),
    B("meta",G(R("defs"),R("target"))),B("ps",G(R("meta"),"params")),
    B("args",G(R("x"),"args")),guard(islist(R("args")),"E_SCHEMA",Cat(R("p"),"/args"),"inputs must be ordered port/value edges"),
    B("seen",H("empty")),B("i",C(0)),
    Keep(Lt(R("i"),Len(R("args"))),B("edge",At(R("args"),R("i"))),B("q",Cat(Cat(R("p"),"/args/"),Num(R("i")))),
         B("f",fields(R("edge"),["port","value"],[],R("q"))),prop("f"),
         B("k",G(R("edge"),"port")),
         guard(And(ident(R("k")),Has(R("ps"),R("k"))),"E_PORT",R("q"),"unknown input port"),
         guard(Not(Has(R("seen"),R("k"))),"E_PORT",R("q"),"duplicate input port"),
         B("seen",Put(R("seen"),R("k"),C(True))),
         B("z",expr(G(R("edge"),"value"),Cat(R("q"),"/value"))),prop("z"),
         guard(compat(G(R("z"),"type"),G(R("ps"),R("k"))),"E_TYPE",R("q"),"argument type mismatch"),
         inc()),
    guard(Eq(Len(R("seen")),Len(R("ps"))),"E_PORT",Cat(R("p"),"/args"),"missing stable input port(s)"),
    B("returns",G(R("meta"),"returns")),
    Once(Not(Eq(H("exits",f=R("meta")),C(["value"]))),
         B("returns",Rec(record=Rec(reason=C("text"),value=R("returns"))))),
    End(OKT(R("returns"))))

fn("expr",["x","env","defs","p"],
    guard(And(isrec(R("x")),And(Has(R("x"),"op"),ident(G(R("x"),"op")))),"E_SCHEMA",R("p"),"expected expression"),
    B("op",G(R("x"),"op")),
    Once(Eq(R("op"),C("const")),B("f",fields(R("x"),["op","value"],[],R("p"))),prop("f"),
         End(H("literal",v=G(R("x"),"value"),p=R("p")))),
    Once(Eq(R("op"),C("ref")),B("f",fields(R("x"),["op","id"],[],R("p"))),prop("f"),
         B("k",G(R("x"),"id")),guard(And(ident(R("k")),Has(R("env"),R("k"))),"E_REF",R("p"),"unbound reference"),
         End(OKT(G(R("env"),R("k"))))),
    Once(Eq(R("op"),C("list")),B("f",fields(R("x"),["op","items"],[],R("p"))),prop("f"),
         B("items",G(R("x"),"items")),guard(islist(R("items")),"E_SCHEMA",R("p"),"expected list items"),
         B("t",H("identity",x=C("any"))),B("i",C(0)),
         Keep(Lt(R("i"),Len(R("items"))),
              B("z",expr(At(R("items"),R("i")),Cat(Cat(R("p"),"/items/"),Num(R("i"))))),prop("z"),
              Once(Eq(R("i"),C(0)),B("t",G(R("z"),"type")),other=[B("t",merge(R("t"),G(R("z"),"type")))]),inc()),
         End(OKT(Rec(list=R("t"))))),
    Once(Eq(R("op"),C("record")),B("f",fields(R("x"),["op","fields"],[],R("p"))),prop("f"),
         B("r",G(R("x"),"fields")),guard(isrec(R("r")),"E_SCHEMA",R("p"),"expected record fields"),
         B("ks",Keys(R("r"))),B("out",H("empty")),B("i",C(0)),
         Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),
              guard(Not(Eq(R("k"),C(""))),"E_SCHEMA",R("p"),"empty field identity"),
              B("z",expr(G(R("r"),R("k")),H("field_path",p=Cat(R("p"),"/fields"),k=R("k")))),prop("z"),
              B("out",Put(R("out"),R("k"),G(R("z"),"type"))),inc()),
         End(OKT(Rec(record=R("out"))))),
    Once(Eq(R("op"),C("prim")),End(H("prim",x=R("x"),env=R("env"),defs=R("defs"),p=R("p")))),
    Once(Eq(R("op"),C("call")),End(H("call_expr",x=R("x"),env=R("env"),defs=R("defs"),p=R("p")))),
    Once(contains(C(["closure","invoke"]),R("op")),End(ERR("E_UNSUPPORTED",R("p"),"closure or invoke outside stage2 wave1"))),
    End(ERR("E_OP",R("p"),Cat(C("unknown expression operation "),R("op")))))

fn("block",["body","env","defs","ret","exits","p"],
    guard(islist(R("body")),"E_SCHEMA",R("p"),"expected ordered body array"),
    B("ended",C(False)),B("i",C(0)),
    Keep(Lt(R("i"),Len(R("body"))),
         B("s",At(R("body"),R("i"))),B("q",Cat(Cat(R("p"),"/"),Num(R("i")))),
         guard(And(isrec(R("s")),And(Has(R("s"),"op"),ident(G(R("s"),"op")))),"E_SCHEMA",R("q"),"expected activation"),
         B("op",G(R("s"),"op")),
         Once(Eq(R("op"),C("bind")),
              B("f",fields(R("s"),["op","target","value"],[],R("q"))),prop("f"),
              B("k",G(R("s"),"target")),guard(ident(R("k")),"E_SCHEMA",R("q"),"invalid binding identity"),
              Once(isunit(G(R("s"),"value")),
                   B("env",P("drop_key",R("env"),R("k"))),
                   other=[B("z",expr(G(R("s"),"value"),Cat(R("q"),"/value"))),prop("z"),
                          B("z",H("env_bind",env=R("env"),k=R("k"),t=G(R("z"),"type"),p=R("q"))),prop("z"),
                          B("env",G(R("z"),"env"))]),
              other=[Once(Eq(R("op"),C("activate")),
                          B("f",fields(R("s"),["op","mode","cond","body"],["else"],R("q"))),prop("f"),
                          B("mode",G(R("s"),"mode")),
                          guard(contains(C(["once","keep"]),R("mode")),"E_SCHEMA",R("q"),"unknown activation mode"),
                          B("z",expr(G(R("s"),"cond"),Cat(R("q"),"/cond"))),prop("z"),
                          guard(compat(G(R("z"),"type"),C("bool")),"E_TYPE",R("q"),"conditional requires bool"),
                          B("yes",block(G(R("s"),"body"),R("env"),Cat(R("q"),"/body"))),prop("yes"),
                          B("falsebody",H("identity",x=C([]))),
                          Once(Has(R("s"),"else"),B("falsebody",G(R("s"),"else"))),
                          Once(Eq(R("mode"),C("once")),
                               B("no",block(R("falsebody"),R("env"),Cat(R("q"),"/else"))),prop("no"),
                               Once(And(G(R("yes"),"ended"),Not(G(R("no"),"ended"))),B("env",G(R("no"),"env")),
                                   other=[Once(And(G(R("no"),"ended"),Not(G(R("yes"),"ended"))),B("env",G(R("yes"),"env")),
                                               other=[B("env",H("join_env",a=G(R("yes"),"env"),b=G(R("no"),"env")))])]),
                               B("ended",Or(R("ended"),And(G(R("yes"),"ended"),G(R("no"),"ended")))),
                               other=[B("loop",H("identity",x=R("env"))),
                                      Once(Not(G(R("yes"),"ended")),
                                           B("loop",H("join_env",a=R("env"),b=G(R("yes"),"env"))),
                                           B("z",H("expr",x=G(R("s"),"cond"),env=R("loop"),defs=R("defs"),p=Cat(R("q"),"/cond(reentry)"))),prop("z"),
                                           guard(compat(G(R("z"),"type"),C("bool")),"E_TYPE",Cat(R("q"),"/cond(reentry)"),"conditional requires bool"),
                                           B("z",block(G(R("s"),"body"),R("loop"),Cat(R("q"),"/body(reentry)"))),prop("z")),
                                      B("no",block(R("falsebody"),R("loop"),Cat(R("q"),"/else"))),prop("no"),
                                      B("env",G(R("no"),"env")),B("ended",Or(R("ended"),G(R("no"),"ended")))]),
                          other=[Once(Eq(R("op"),C("end")),
                                      B("f",fields(R("s"),["op","value"],["reason","target"],R("q"))),prop("f"),
                                      Once(Has(R("s"),"target"),guard(Eq(G(R("s"),"target"),C("current")),"E_END",R("q"),"end must target current instance")),
                                      B("reason",H("identity",x=C("value"))),
                                      Once(Has(R("s"),"reason"),B("reason",G(R("s"),"reason"))),
                                      guard(And(ident(R("reason")),contains(R("exits"),R("reason"))),"E_END",R("q"),"undeclared reason"),
                                      B("z",expr(G(R("s"),"value"),Cat(R("q"),"/value"))),prop("z"),
                                      guard(compat(G(R("z"),"type"),R("ret")),"E_TYPE",R("q"),"return type mismatch"),
                                      B("ended",C(True)),
                                      other=[Once(contains(C(["emit","wait","spawn","join","atomic"]),R("op")),
                                                  End(ERR("E_UNSUPPORTED",R("q"),"activation effect outside stage2 wave1"))),
                                             End(ERR("E_OP",R("q"),Cat(C("unknown activation "),R("op"))))])])]),
         inc()),
    End(Rec(ok=C(True),env=R("env"),ended=R("ended"))))

fn("header",["f","p"],
    B("z",fields(R("f"),["params","returns","body"],["exits","type_params"],R("p"))),prop("z"),
    Once(Has(R("f"),"type_params"),
         guard(islist(G(R("f"),"type_params")),"E_TYPE",R("p"),"invalid type parameters"),
         guard(Eq(Len(G(R("f"),"type_params")),C(0)),"E_UNSUPPORTED",R("p"),"generic definitions outside stage2 wave1")),
    B("exits",H("exits",f=R("f"))),
    guard(islist(R("exits")),"E_SCHEMA",R("p"),"invalid exits"),
    guard(Not(Eq(Len(R("exits")),C(0))),"E_SCHEMA",R("p"),"empty exits"),
    B("seen",H("empty")),B("i",C(0)),Keep(Lt(R("i"),Len(R("exits"))),
         B("reason",At(R("exits"),R("i"))),
         guard(ident(R("reason")),"E_SCHEMA",R("p"),"invalid end reason"),
         guard(Not(Has(R("seen"),R("reason"))),"E_SCHEMA",R("p"),"duplicate end reason"),
         B("seen",Put(R("seen"),R("reason"),C(True))),inc()),
    B("params",G(R("f"),"params")),guard(isrec(R("params")),"E_SCHEMA",Cat(R("p"),"/params"),"expected parameter map"),
    B("ks",Keys(R("params"))),B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),
         guard(Not(Eq(R("k"),C(""))),"E_TYPE",R("p"),"empty parameter identity"),
         B("z",typ(G(R("params"),R("k")),R("p"))),prop("z"),inc()),
    B("z",typ(G(R("f"),"returns"),R("p"))),prop("z"),
    guard(islist(G(R("f"),"body")),"E_SCHEMA",Cat(R("p"),"/body"),"body must be array"),End(OK()))
fn("check",["source"],
    B("p",C("$")),B("z",fields(R("source"),["schema","entry","defs"],["imports"],R("p"))),prop("z"),
    guard(And(P("is_i64",G(R("source"),"schema")),Eq(G(R("source"),"schema"),C(1))),"E_SCHEMA",R("p"),"unknown graph schema"),
    Once(Has(R("source"),"imports"),End(ERR("E_UNSUPPORTED",C("$/imports"),"foreign imports outside stage2 wave1"))),
    B("defs",G(R("source"),"defs")),guard(And(isrec(R("defs")),Not(Eq(Len(R("defs")),C(0)))),"E_SCHEMA",C("$/defs"),"defs must be nonempty map"),
    B("entry",G(R("source"),"entry")),guard(And(ident(R("entry")),Has(R("defs"),R("entry"))),"E_REF",C("$/entry"),"unknown entry"),
    B("ks",Keys(R("defs"))),B("i",C(0)),
    Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),B("p",H("field_path",p=C("$/defs"),k=R("k"))),
         guard(Not(Eq(R("k"),C(""))),"E_SCHEMA",R("p"),"empty def ID"),
         B("z",H("header",f=G(R("defs"),R("k")),p=R("p"))),prop("z"),inc()),
    B("i",C(0)),Keep(Lt(R("i"),Len(R("ks"))),B("k",At(R("ks"),R("i"))),B("p",Cat(H("field_path",p=C("$/defs"),k=R("k")),"/body")),
         B("f",G(R("defs"),R("k"))),
         B("z",H("block",body=G(R("f"),"body"),env=G(R("f"),"params"),defs=R("defs"),ret=G(R("f"),"returns"),exits=H("exits",f=R("f")),p=R("p"))),prop("z"),
         guard(G(R("z"),"ended"),"E_END",R("p"),"not all finite paths end"),inc()),End(OK()))

out={"schema":1,"entry":"check","defs":D}
Path(__file__).with_name("checker_exits.json").write_text(json.dumps(out,ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n",encoding="utf-8")
