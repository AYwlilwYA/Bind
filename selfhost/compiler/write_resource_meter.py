"""Mechanical Bind graph authoring for independent wave2 resource meter.

This file is NOT part of frozen wave1 checker integration. It emits pure Bind
algorithms that preflight type expansion without constructing substituted
types, and a bounded logical JSON metric. No compilation input is read here.
"""
import json
from pathlib import Path
D={}
def C(x):return {"op":"const","value":x}
def R(k):return {"op":"ref","id":k}
def P(n,*xs):return {"op":"prim","name":n,"args":list(xs)}
def H(n,**xs):return {"op":"call","target":"check.meter."+n,"args":[{"port":k,"value":v} for k,v in xs.items()]}
def B(k,x):return {"op":"bind","target":k,"value":x}
def E(x):return {"op":"end","value":x}
def Once(c,*body,other=None):return {"op":"activate","mode":"once","cond":c,"body":list(body),**({"else":other} if other is not None else {})}
def Keep(c,*body):return {"op":"activate","mode":"keep","cond":c,"body":list(body)}
def Rec(**xs):return {"op":"record","fields":xs}
def G(x,k):return P("get",x,C(k) if isinstance(k,str) else k)
def Has(x,k):return P("has",x,C(k) if isinstance(k,str) else k)
def eq(a,b):return P("eq",a,b)
def lt(a,b):return P("lt",a,b)
def le(a,b):return P("le",a,b)
def add(a,b):return P("add",a,b)
def sub(a,b):return P("sub",a,b)
def not_(a):return P("not",a)
def and_(a,b):return P("and",a,b)
def or_(a,b):return P("or",a,b)
def len_(a):return P("len",a)
def keys(a):return P("keys",a)
def err(code,msg):return Rec(ok=C(False),code=C(code),path=R("p"),error=C(msg))
def guard(c,msg="logical type resource limit exceeded",code="E_RESOURCE"):return Once(not_(c),E(err(code,msg)))
def prop(k):return Once(not_(G(R(k),"ok")),E(R(k)))
def inc(k="i"):return B(k,add(R(k),C(1)))
def metric(n,b):return Rec(ok=C(True),nodes=n,bytes=b)
def fn(n,ps,*body,entry=False,ret="any"):
    D[n if entry else "check.meter."+n]={"params":{k:"any" for k in ps},"returns":ret,"body":list(body)}

# UTF8 byte count is explicit and chunked. A huge Unicode string never turns
# into an enormous list of byte values merely to count it.
fn("text_bytes_bounded",["x","limit","p"],
   guard(P("is_text",R("x")),"expected text for metric","E_TYPE"),
   B("cp",len_(R("x"))),guard(le(R("cp"),R("limit"))),
   B("i",C(0)),B("bytes",C(0)),
   Keep(lt(R("i"),R("cp")),
        B("end",add(R("i"),C(2048))),
        Once(lt(R("cp"),R("end")),B("end",R("cp"))),
        B("part",P("slice",R("x"),R("i"),R("end"))),
        B("n",len_(P("text_bytes",R("part")))),
        guard(le(R("n"),sub(R("limit"),R("bytes")))),
        B("bytes",add(R("bytes"),R("n"))),B("i",R("end"))),
   E(metric(C(0),R("bytes"))))

# Accumulate exact logical transport metric: every JSON value node costs
# 8bytes, every object key costs a node and 8bytes plus UTF8 payload length.
# Every occurrence counts, irrespective of immutable C++ Value sharing.
fn("walk",["x","nlim","blim","depth","p"],
   guard(le(R("depth"),C(160)),"logical type depth exceeds 160"),
   guard(and_(le(C(1),R("nlim")),le(C(8),R("blim")))),
   B("n",C(1)),B("b",C(8)),
   Once(P("is_text",R("x")),
        B("z",H("text_bytes_bounded",x=R("x"),limit=sub(R("blim"),R("b")),p=R("p"))),prop("z"),
        E(metric(R("n"),add(R("b"),G(R("z"),"bytes"))))),
   Once(P("is_list",R("x")),
        guard(le(len_(R("x")),sub(R("nlim"),R("n")))),
        B("i",C(0)),Keep(lt(R("i"),len_(R("x"))),
            B("z",H("walk",x=G(R("x"),R("i")),nlim=sub(R("nlim"),R("n")),blim=sub(R("blim"),R("b")),depth=add(R("depth"),C(1)),p=R("p"))),
            prop("z"),B("n",add(R("n"),G(R("z"),"nodes"))),B("b",add(R("b"),G(R("z"),"bytes"))),inc()),
        E(metric(R("n"),R("b")))),
   Once(P("is_record",R("x")),
        guard(le(P("mul",len_(R("x")),C(2)),sub(R("nlim"),R("n")))),
        B("keys",keys(R("x"))),B("i",C(0)),
        Keep(lt(R("i"),len_(R("keys"))),
             B("k",G(R("keys"),R("i"))),
             guard(and_(lt(R("n"),R("nlim")),le(C(8),sub(R("blim"),R("b"))))),
             B("z",H("text_bytes_bounded",x=R("k"),limit=sub(sub(R("blim"),R("b")),C(8)),p=R("p"))),prop("z"),
             B("n",add(R("n"),C(1))),B("b",add(add(R("b"),C(8)),G(R("z"),"bytes"))),
             B("z",H("walk",x=G(R("x"),R("k")),nlim=sub(R("nlim"),R("n")),blim=sub(R("blim"),R("b")),depth=add(R("depth"),C(1)),p=R("p"))),prop("z"),
             B("n",add(R("n"),G(R("z"),"nodes"))),B("b",add(R("b"),G(R("z"),"bytes"))),inc()),
        E(metric(R("n"),R("b")))),
   guard(or_(P("is_unit",R("x")),or_(P("is_i64",R("x")),P("is_bool",R("x")))),"not a portable JSON type descriptor","E_TYPE"),
   E(metric(R("n"),R("b"))))

fn("kind",["t","k"],E(and_(P("is_record",R("t")),and_(eq(len_(R("t")),C(1)),Has(R("t"),R("k"))))),ret="bool")

# Project one-step substitution only at type positions. A mapped variable is
# measured as its actual type with walk(), not recursively substituted.
# Generic record duplication is predicted before any result is materialized.
fn("project",["t","subs","nlim","blim","depth","p"],
   guard(le(R("depth"),C(160)),"generic type expansion depth limit"),
   Once(and_(P("is_text",R("t")),Has(R("subs"),R("t"))),
        E(H("walk",x=G(R("subs"),R("t")),nlim=R("nlim"),blim=R("blim"),depth=R("depth"),p=R("p")))),
   Once(or_(H("kind",t=R("t"),k=C("list")),H("kind",t=R("t"),k=C("cell"))),
        # list/cell wrapper: one map node + key node (4 bytes string).
        guard(and_(le(C(2),R("nlim")),le(C(20),R("blim")))),
        B("k",G(keys(R("t")),C(0))),
        B("z",H("project",t=G(R("t"),R("k")),subs=R("subs"),nlim=sub(R("nlim"),C(2)),blim=sub(R("blim"),C(20)),depth=add(R("depth"),C(1)),p=R("p"))),
        prop("z"),E(metric(add(C(2),G(R("z"),"nodes")),add(C(20),G(R("z"),"bytes"))))),
   Once(and_(H("kind",t=R("t"),k=C("record")),P("is_record",G(R("t"),"record"))),
        guard(and_(le(C(3),R("nlim")),le(C(30),R("blim")))),
        B("r",G(R("t"),"record")),B("n",C(3)),B("b",C(30)),
        guard(le(P("mul",len_(R("r")),C(2)),sub(R("nlim"),R("n")))),
        B("keys",keys(R("r"))),B("i",C(0)),
        Keep(lt(R("i"),len_(R("keys"))),
             B("k",G(R("keys"),R("i"))),
             guard(and_(lt(R("n"),R("nlim")),le(C(8),sub(R("blim"),R("b"))))),
             B("z",H("text_bytes_bounded",x=R("k"),limit=sub(sub(R("blim"),R("b")),C(8)),p=R("p"))),prop("z"),
             B("n",add(R("n"),C(1))),B("b",add(add(R("b"),C(8)),G(R("z"),"bytes"))),
             B("z",H("project",t=G(R("r"),R("k")),subs=R("subs"),nlim=sub(R("nlim"),R("n")),blim=sub(R("blim"),R("b")),depth=add(R("depth"),C(2)),p=R("p"))),prop("z"),
             B("n",add(R("n"),G(R("z"),"nodes"))),B("b",add(R("b"),G(R("z"),"bytes"))),inc()),
        E(metric(R("n"),R("b")))),
   # Closure/nominal descriptors not part of wave1 substitution: measure
   # their literal structure, do not substitute inside nested binder scopes.
   E(H("walk",x=R("t"),nlim=R("nlim"),blim=R("blim"),depth=R("depth"),p=R("p"))))

fn("measure_type",["source"],
   E(H("walk",x=R("source"),nlim=C(16384),blim=C(1048576),depth=C(0),p=C("$type"))),entry=True)
fn("project_type",["source"],
   B("p",C("$type")),
   guard(and_(P("is_record",R("source")),and_(Has(R("source"),C("type")),Has(R("source"),C("substitutions")))),"expected type/substitutions","E_SCHEMA"),
   B("subs",G(R("source"),"substitutions")),guard(P("is_record",R("subs")),"expected substitution map","E_SCHEMA"),
   E(H("project",t=G(R("source"),"type"),subs=R("subs"),nlim=C(16384),blim=C(1048576),depth=C(0),p=R("p"))),entry=True)

Path(__file__).with_name("resource_meter.json").write_text(json.dumps({"schema":1,"entry":"measure_type","defs":D},ensure_ascii=False,separators=(",",":"),sort_keys=True)+"\n",encoding="utf-8")
